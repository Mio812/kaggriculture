# -*- coding: utf-8 -*-
# 0926 对手意图 · 影子副本(USER「只从数据上学习, 意图没学习到」):
#   天梯 2200+ 在役票真实局里 ~一半对手 = 我方内嵌底盘本身(144 步起逐步 100% 复现 7/20, ≥94% 另 5 局, intent/shadow_fidelity.py);
#   对手私有仓/种子/背包可用内嵌引擎逐步精确追踪(20 局 574/574 步, intent/shadow_track.py)。
#   做法: 第 0 步起每步跑一份「影子对手」(内嵌底盘源码另开命名空间, 原生路由 = 裸 tetsutani), 喂它对手视角观测(公开部分取真实观测, 私有部分取追踪值)
#   ⇒ 预测对手本步动作;下一步用引擎单步推演(我方真实动作 + 影子预测动作)更新对手私有, 并用对手公开的钱(容差 SH_TOL)与单位位置自检,
#   一旦不符(非同版本克隆 / 对手换带)即永久关闭, 退回原行为。影子预测的对手本步市场单 → 底盘 CXD 对手模型(_CXD_MODELS)。
#   上限实验(对手真实当步卖单 → CXD, intent/oracle_cxd.py): 对裸 tetsutani 两网格 150 → 165 / 256。
#   用法: python tools/patch_shadow.py <in.py(h28 起)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
BLOCK = r'''

# ---------------- 对手影子副本(0926, 对手意图) ----------------
SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0
_SH = {}


def _sh_init():
    try:
        import zlib as _z, base64 as _b
        src_ = _z.decompress(_b.b64decode(_V43_SRC)).decode('utf-8') if _V43_SRC else open(HYBRID_SRC, encoding='utf-8').read()
        ns2 = {'__name__': '_v43shadow'}
        exec(compile(src_, '_v43shadow', 'exec'), ns2)
        cs = [v for k, v in ns2.items() if callable(v) and getattr(v, '__module__', None) == '_v43shadow']
        m, c = _j1_engine()
        if not cs or m is None: _SH['on'] = False; return
        _SH.update(agent=cs[-1], ns=ns2, on=True, L=m.Lite(1), n=0)
    except Exception:
        _SH['on'] = False


def _sh_decode(S, p, m, c):
    FLEN, FBASE, MAXU, NT, INVP, NI, NC = c['FLEN'], c['FBASE'], c['MAXU'], c['NT'], c['INVP'], c['N_ITEMS'], c['N_CROPS']
    d = FBASE + p * FLEN; tl = d + 4 + 2 * MAXU; pv = tl + 100 * NT; iv = pv + 1 + NI + NC; nu = int(S[d + 3])
    names = m.ITEM_NAMES
    shed = {names[i]: int(S[pv + 1 + i]) for i in range(NI) if int(S[pv + 1 + i]) > 0}
    seeds = {names[i]: int(S[pv + 1 + NI + i]) for i in range(NC) if int(S[pv + 1 + NI + i]) > 0}
    invs = []
    for u in range(nu):
        inv = {}
        for kk in range(INVP):
            it = int(S[iv + (u * INVP + kk) * 2]); q = int(S[iv + (u * INVP + kk) * 2 + 1])
            if it >= 0 and q > 0: inv[names[it]] = inv.get(names[it], 0) + q
        invs.append(inv)
    return {'shed': shed, 'seeds': seeds, 'inventories': invs}


def _sh_off(step, why):
    _SH['on'] = False; _SH['off_at'] = (step, why); _SH['pred'] = None


def _sh_predict(obs, step):
    """返回影子对手本步动作(dict)或 None(未开 / 已关)。"""
    me = int(obs.get('player', 0)); op = 1 - me
    if step == 0:
        _SH.clear(); _sh_init()
        if not _SH.get('on'): return None
        _SH['priv'] = json.loads(json.dumps(obs.get('private') or {}))      # 开局双方私有状态对称
    elif not _SH.get('on'): return None
    else:
        last = _SH.get('last')
        if not last or last[0] != step - 1: _sh_off(step, 'gap'); return None
        _, S_prev, a_me, a_op = last
        m, c = _j1_engine(); L = _SH['L']; L.set_flat(S_prev, 7919 + step)
        r = [None, None]; r[me] = m.encode_tape([a_me], 1, c); r[op] = m.encode_tape([a_op], 1, c)
        L.step_rec(r[0], r[1]); S2 = L.observe_flat()
        fr = obs['farms'][op]
        if abs(L.money(op) - float(fr.get('money', 0) or 0)) > SH_TOL: _sh_off(step, 'money'); return None
        FLEN, FBASE, MAXU = c['FLEN'], c['FBASE'], c['MAXU']; d = FBASE + op * FLEN; nu = int(S2[d + 3])
        pos_sim = [[int(S2[d + 4 + u]), int(S2[d + 4 + MAXU + u])] for u in range(nu)]
        pos_real = ([list(fr.get('farmer') or [4, 4])] + [list(h) for h in (fr.get('hands') or [])])[:MAXU]
        if pos_sim != pos_real: _sh_off(step, 'pos'); return None
        _SH['priv'] = _sh_decode(S2, op, m, c)
    try:
        if step >= 700 and float(obs.get('remainingOverageTime', 60)) < SH_MIN_OVER: _sh_off(step, 'time'); return None
    except Exception: pass
    o2 = json.loads(json.dumps(obs)); o2['player'] = op; o2['private'] = json.loads(json.dumps(_SH['priv']))
    pa = _SH['agent'](o2, None)
    _SH['pred'] = json.loads(json.dumps(pa)) if isinstance(pa, dict) else None; _SH['n'] = _SH.get('n', 0) + 1
    return _SH['pred']


def _sh_commit(obs, step, action):
    """我方本步动作定稿后:记下(本步状态 + 双方动作), 供下一步推演核对。"""
    if not _SH.get('on') or _SH.get('pred') is None: return
    try:
        m, c = _j1_engine(); me = int(obs.get('player', 0))
        _SH['last'] = (step, m.encode_state(obs, me, c, _SH['priv']), json.loads(json.dumps(action)), _SH['pred'])
    except Exception:
        _sh_off(step, 'commit')

'''
rep("\n\ndef agent(obs, config=None):\n", BLOCK + "\ndef agent(obs, config=None):\n")
rep("                _ha = _HY['agent'](obs, config)\n",
    "                if SHADOW:                                                  # 0926: 影子对手本步市场单 → 底盘 CXD 对手模型\n"
    "                    try:\n"
    "                        _pm = _sh_predict(obs, step); _nsx = _HY['ns']\n"
    "                        if '_CXD_MODELS' in _nsx:\n"
    "                            _mk = [list(o) for o in ((_pm or {}).get('market') or []) if o] if _pm is not None else []\n"
    "                            _nsx['_CXD_MODELS'][:] = [_mk] if _mk else []\n"
    "                    except Exception:\n"
    "                        _sh_off(step, 'predict-exc')\n"
    "                _ha = _HY['agent'](obs, config)\n")
rep("                if OPPID or J1C_LIVEOPP > 0: _state.setdefault('acts', []).append(_ha)",
    "                if SHADOW: _sh_commit(obs, step, _ha)\n"
    "                if OPPID or J1C_LIVEOPP > 0: _state.setdefault('acts', []).append(_ha)")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
