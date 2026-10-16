# -*- coding: utf-8 -*-
# 0914 J1 线上接入:VT7_J1=1 时, step 144(d6 h0)不用静态店序表, 而用精确引擎 rollout 在全部路线里选续带:
#   状态 = 观测(我方 private 精确, 对手 private 用我方的镜像估计);候选 = ROUTES 全部(照 agent 的 END 切换逻辑展开成整局带);
#   对手模型 = 表路线 + tape_cands 同店对候选 + 路线 0(取 K 条);未来店序 = 已开 + 均匀采样 S 条;判据 = 终局钱差均值;
#   预算护栏:先评表路线, 超过 J1_BUDGET 秒即停, 用当前最好;引擎不可用则退回表。离线仪器 intent/j1_search.py(lib+mirror K3S3 = +8.1k/局)。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert 'VT7_J1' not in s
old = "SHED_GUARD = os.environ.get('VT7_SHED_GUARD', '0') == '1'"
i = s.index(old)
block = '''J1 = os.environ.get('VT7_J1', '0') == '1'                     # 判断层①(0914):d6 h0 用精确引擎 rollout 选续带(替代静态店序表)
J1_K = int(os.environ.get('VT7_J1_K', '3')); J1_S = int(os.environ.get('VT7_J1_S', '3')); J1_BUDGET = float(os.environ.get('VT7_J1_BUDGET', '0.75'))
_J1 = {}


def _j1_engine():
    """dev 态: engine/kglite.py;打包态: 打包器注入的 _kg_engine()。返回 (module, consts) 或 (None, None)。"""
    if 'mod' in _J1: return _J1['mod'], _J1['c']
    m = None
    try:
        if '_kg_engine' in globals(): m = globals()['_kg_engine']()
        else:
            import importlib.util as _ilu
            spec = _ilu.spec_from_file_location('kglite', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'engine', 'kglite.py'))
            m = _ilu.module_from_spec(spec); spec.loader.exec_module(m)
        lib, c = m.load()
        if lib is None: m = None
    except Exception:
        m = None
    _J1['mod'] = m; _J1['c'] = (m._CONST if m else None)
    return _J1['mod'], _J1['c']


def _j1_full_route(rid):
    T = ROUTES[rid]
    if rid in NOSWITCH or rid >= 13: return T
    return T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]


def _j1_pick(obs, step, shops):
    import time as _t, random as _r
    t0 = _t.time(); m, c = _j1_engine()
    table_pick = TABLE.get(tuple(shops[:2]), 0)
    if m is None: return table_pick, 'no-engine'
    my = int(obs.get('player', 0))
    S_est = m.encode_state(obs, my, c, obs.get('private'))
    if 'cand' not in _J1: _J1['cand'] = {}
    cand = _J1['cand']
    def enc(rid):
        if rid not in cand: cand[rid] = m.encode_tape(_j1_full_route(rid), 719, c)
        return cand[rid]
    tc = (_R.get('tape_cands') or {}).get('|'.join(shops[:2]), [])
    ids = [table_pick] + [int(x.get('id')) for x in tc] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    models = [enc(i) for i in seen[:J1_K]]
    rng = _r.Random(step * 7919 + sum(m.SHOPS.index(x) for x in shops if x in m.SHOPS))
    futures = [list(shops) + [rng.choice(m.SHOPS) for _ in range(8 - len(shops))] for _ in range(J1_S)]
    REC = c['REC']; off = step * REC; n = 719 - step
    def value(rid):
        A = enc(rid); tot = 0.0; k = 0
        for B in models:
            for sh in futures:
                m.set_shop_schedule(sh); L = m.Lite(1); L.set_flat(S_est, 0)
                a, b = (A, B) if my == 0 else (B, A)
                m0, m1, _ = L.rollout(a[off:], b[off:], n); tot += (m0 - m1) if my == 0 else (m1 - m0); k += 1
        return tot / max(1, k)
    order = [table_pick] + [r for r in sorted(ROUTES) if r != table_pick]
    best, bestv, ne = table_pick, None, 0
    for rid in order:
        if _t.time() - t0 > J1_BUDGET and bestv is not None: break
        v = value(rid); ne += 1
        if bestv is None or v > bestv: best, bestv = rid, v
    try: m.set_shop_schedule([])
    except Exception: pass
    _J1['last'] = {'pick': best, 'table': table_pick, 'value': bestv, 'evaluated': ne, 'secs': round(_t.time() - t0, 3)}
    return best, _J1['last']


'''
s = s[:i] + block + s[i:]
old2 = "    if step >= 144 and not _state.get('day6'):\n        shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])[:2]\n        _state['route'] = TABLE.get(tuple(shops), 0) if FORCE_ROUTE is None else FORCE_ROUTE\n        _state['day6'] = True\n"
new2 = ("    if step >= 144 and not _state.get('day6'):\n        shops_all = list(((obs.get('town') or {}).get('unlocked_shops')) or [])\n        shops = shops_all[:2]\n"
        "        if FORCE_ROUTE is not None: _state['route'] = FORCE_ROUTE\n"
        "        elif J1:\n            try: _state['route'] = _j1_pick(obs, step, shops_all)[0]\n            except Exception: _state['route'] = TABLE.get(tuple(shops), 0)\n"
        "        else: _state['route'] = TABLE.get(tuple(shops), 0)\n        _state['day6'] = True\n")
assert old2 in s, 'day6 block not found'; s = s.replace(old2, new2)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: J1 added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"SHED_GUARD = os.environ.get('VT7_SHED_GUARD'\"):\n"
new3 = ("    elif ln.startswith(\"J1 = os.environ.get('VT7_J1'\"):\n        out.append('J1 = %s' % ('True' if flags.get('J1', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"J1_K = int(os.environ.get('VT7_J1_K'\"):\n        out.append('J1_K = %d; J1_S = %d; J1_BUDGET = %.2f' % (int(flags.get('J1_K', '3')), int(flags.get('J1_S', '3')), float(flags.get('J1_BUDGET', '0.75'))))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: J1 flags')
