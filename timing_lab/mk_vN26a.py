# Build /home/mio/kaggriculture/dev/vN26a.py = vN22a.py + hold_sell knob (backpack-side sell timing).
# Pure textual patches on the parent so the diff is auditable; parent is never modified.
import hashlib, io, os, sys

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vN26a.py'
PARENT_MD5 = 'a7356c543a72b9022ef2365c84a598a3'

s = open(SRC, encoding='utf-8').read()
assert hashlib.md5(s.encode('utf-8')).hexdigest() == PARENT_MD5, 'parent md5 mismatch'

PATCHES = []


def sub(old, new, tag):
    PATCHES.append((old, new, tag))


# ---------------------------------------------------------------- P1: knobs
sub("'chain_lock': 0, 'chain_min': 0.0}",
    "'chain_lock': 0, 'chain_min': 0.0, 'hold_sell': '', 'hold_k': 1.0, 'hold_drop_mode': 1}",
    'P1 knobs')

# ---------------------------------------------------------------- P2: parser
sub("_KEEP = {}\n",
    "_KEEP = {}\n"
    "_HOLDC = {}\n"
    "def _hold_map(s):\n"
    "    # 背包侧延卖表: 'STRAWBERRY:17,TOMATO:21,EGG:21' -> {'STRAWBERRY': 17, ...}. 空串 = 关(父版本行为逐位不动)\n"
    "    if _HOLDC.get('s') != s:\n"
    "        d = {}\n"
    "        for part in str(s or '').replace(';', ',').split(','):\n"
    "            k, _, v = part.strip().partition(':')\n"
    "            k = k.strip().upper()\n"
    "            if not k or not v.strip(): continue\n"
    "            try: d[k] = int(float(v))\n"
    "            except Exception: pass\n"
    "        _HOLDC['s'] = s; _HOLDC['d'] = d\n"
    "    return _HOLDC['d']\n",
    'P2 parser')

# ---------------------------------------------------------------- P3: per-step hold table
sub("    fert_keep = PLAN['fert_keep']\n",
    "    fert_keep = PLAN['fert_keep']\n"
    "    # 背包侧延卖(hold_sell): 对手不卖的品种压在背包里不入仓, 到点 PLACE 入仓 + 同步下 SELL(仓满 100 时 PLACE 溢出留背包, DROP 会销毁)\n"
    "    _HS = _hold_map(_P['hold_sell']) if _P['hold_sell'] else {}\n"
    "    if PLAN['day29']: _HS = {}   # 收官日照旧全清仓, 不留货\n",
    'P3 hold table')

# ---------------------------------------------------------------- P4: carried_value hoist
OLD_CV = """    def carried_value(inv_):
        # 麦/肥只在「已无喂食/施肥需求」时算可交付(否则取来的投入品会被当成该放回的货, 仓边取放死循环)
        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon, 'TOMATO': p_tomato}
        if unfed_total == 0 and not _P['drop_prod_only']: pv_['WHEAT'] = p_wheat
        if due_total == 0 and not _P['drop_prod_only']: pv_['FERTILIZER'] = p_fert
        return sum(inv_.get(k, 0) * pv_.get(k, 0) for k in _PRODUCTS), sum(inv_.get(k, 0) for k in pv_)   # 麦/肥是投入品: 取来是为了喂/施, 不计入「该放回仓」的价值(否则仓边 取→放→取 死循环)
"""
NEW_CV = """    # 麦/肥只在「已无喂食/施肥需求」时算可交付(否则取来的投入品会被当成该放回的货, 仓边取放死循环)
    _PVF = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon, 'TOMATO': p_tomato}
    if unfed_total == 0 and not _P['drop_prod_only']: _PVF['WHEAT'] = p_wheat
    if due_total == 0 and not _P['drop_prod_only']: _PVF['FERTILIZER'] = p_fert
    _PVD = {k_: v_ for k_, v_ in _PVF.items() if k_ not in _HS} if _HS else _PVF   # 送仓决策价: 延卖品记 0(继续背着)
    def carried_value(inv_):
        return sum(inv_.get(k, 0) * _PVD.get(k, 0) for k in _PRODUCTS), sum(inv_.get(k, 0) for k in _PVD)   # 麦/肥是投入品: 取来是为了喂/施, 不计入「该放回仓」的价值(否则仓边 取→放→取 死循环)
"""
sub(OLD_CV, NEW_CV, 'P4 carried_value')

# ---------------------------------------------------------------- P5: options
OLD_DROP = "            opts.append((cv * liq / (1.0 + cwk * ds), ds, ('drop', sh)))\n"
NEW_DROP = """            if _HS and _P['hold_drop_mode'] == 1 and any(inv_.get(k_, 0) > 0 for k_ in _HS):
                # 背上有延卖品: DROP 会把整包倒进仓(且溢出销毁) ⇒ 改成 PLACE 单品, 只送最值钱的非延卖品, 延卖品留背包
                _cand = [(inv_.get(k_, 0) * _PVD.get(k_, 0.0), k_) for k_ in _PVD if inv_.get(k_, 0) > 0]
                if _cand:
                    _bi = max(_cand)[1]
                    opts.append((cv * liq / (1.0 + cwk * ds), ds, ('hplace', _bi, inv_.get(_bi, 0), sh)))
            else:
                opts.append((cv * liq / (1.0 + cwk * ds), ds, ('drop', sh)))
        if _HS:
            # 到点的延卖品: 强选项(整批市价, 不打 liq 折), 走到最近仓格 PLACE; hour+ds<=23 才来得及在今天落地
            for _it in _HS:
                _q = inv_.get(_it, 0)
                if _q <= 0 or hour < _HS[_it] or hour + ds > 23: continue
                _v = _q * _PVF.get(_it, 0.0) * _P['hold_k']
                if _v > 0: opts.append((_v / (1.0 + cwk * ds), ds, ('hplace', _it, _q, sh)))
"""
sub(OLD_DROP, NEW_DROP, 'P5 options')

# ---------------------------------------------------------------- P6: executor
OLD_EX = "        elif kind == 'drop':\n            sh = sel[1]; m = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m] if m else ['DROP']\n"
NEW_EX = ("        elif kind == 'drop':\n            sh = sel[1]; m = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m] if m else ['DROP']\n"
          "        elif kind == 'hplace':\n"
          "            _it, _q, sh = sel[1], sel[2], sel[3]; m = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m] if m else ['PLACE', _it, int(_q)]\n")
sub(OLD_EX, NEW_EX, 'P6 executor')

# ---------------------------------------------------------------- P7: market patch after dispatch
OLD_RET = "    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}\n"
NEW_RET = """    if _HS:
        # 引擎 sim.hpp:341 单位动作先于市场结算 ⇒ 本步 PLACE 进仓的货本步就能卖. 卖单量 = 仓存 + 本步我方入仓量
        _pl = {}
        for _o in ops:
            if _o and len(_o) >= 3 and _o[0] == 'PLACE' and _o[1] in _HS: _pl[_o[1]] = _pl.get(_o[1], 0) + int(_o[2])
        if _pl:
            _byit = {}
            for _o in market:
                if _o and _o[0] == 'SELL' and _o[1] not in _byit: _byit[_o[1]] = _o
            for _it in sorted(_pl):
                _tot = int(shed.get(_it, 0)) + int(_pl[_it])
                _ex = _byit.get(_it)
                if _ex is not None:
                    if _tot > _ex[2]: _ex[2] = _tot          # 并进已有卖单: 不占新单位, 不动 10 单上限
                elif len(market) < 10: market.append(['SELL', _it, _tot])
    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
"""
sub(OLD_RET, NEW_RET, 'P7 market')

# ---------------------------------------------------------------- apply
out = s
for old, new, tag in PATCHES:
    n = out.count(old)
    assert n == 1, 'patch %s matched %d times' % (tag, n)
    out = out.replace(old, new)

hdr = ('# vN26a: vN22a + _P["hold_sell"] —— 背包侧卖出择时(空串 = 与 vN22a 逐位相同).\n'
       '#   "STRAWBERRY:17,TOMATO:21,EGG:21": 到点前该品在送仓决策里记 0 值(继续背着), 到点后强选项走仓格 PLACE, 并在同一步的 market 里把该品卖单量补成 仓存+本步入仓.\n'
       '#   为什么 PLACE 不 DROP: 仓上限 100, DROP 溢出销毁而 PLACE 溢出留背包(MECHANICS L343-356 vs L397-408).\n'
       '#   父版本 vN22a.py md5 a7356c543a72b9022ef2365c84a598a3, 生成器 timing_lab/mk_vN26a.py\n')
out = hdr + out
open(DST, 'w', encoding='utf-8').write(out)
print('wrote %s  md5=%s  lines=%d' % (DST, hashlib.md5(out.encode('utf-8')).hexdigest(), out.count('\n')))
print('parent untouched md5=%s' % hashlib.md5(open(SRC, encoding='utf-8').read().encode('utf-8')).hexdigest())
