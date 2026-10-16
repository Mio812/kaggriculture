# -*- coding: utf-8 -*-
# 0914 J1c:在 216/288/360 步(d9/d12/d15 h0)按状态键(tiles_nw + farmer, 与 tape_states.farm_state 同口径)找动作兼容的候选路线,
#   用精确 rollout 再选一次(K/S 同 J1);候选 <2 或引擎不可用则不动。离线仪器: T0=216 表续 −3,756 → 再选 +3,859(神谕 +4,994), 13 局。
#   需要打包 routes_tetsutani_v4.json(含 state_keys)。VT7_J1C=1 开关;VT7_J1C_STEPS 默认 216,288,360。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert 'VT7_J1C' not in s
old = "_J1 = {}\n"
new = '''_J1 = {}
J1C = os.environ.get('VT7_J1C', '0') == '1'
J1C_STEPS = [int(x) for x in os.environ.get('VT7_J1C_STEPS', '216,288,360').split(',') if x]


def _j1_cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    k = x.get('kind')
    if k == 'WEED': return None
    return (k, x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'),
            x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))


def _j1_key(obs):
    import hashlib as _hl
    f = obs['farms'][int(obs.get('player', 0))]
    h = lambda x: _hl.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
    return h([[_j1_cell(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])


def _j1c_repick(obs, step):
    """同键候选里用 rollout 再选;返回 (rid, info)"""
    import time as _t, random as _r
    t0 = _t.time(); m, c = _j1_engine()
    cur = _state['route']
    if m is None: return cur, 'no-engine'
    keys = _R.get('state_keys') or {}
    mykey = _j1_key(obs)
    cands = [int(r) for r in keys if (keys[r] or {}).get(str(step)) == mykey and int(r) in ROUTES]
    if cur not in cands or len(cands) < 2: return cur, {'cands': len(cands), 'cur_in': cur in cands}
    my = int(obs.get('player', 0)); shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])
    S_est = m.encode_state(obs, my, c, obs.get('private'))
    if 'cand' not in _J1: _J1['cand'] = {}
    cand = _J1['cand']
    def enc(rid):
        if rid not in cand: cand[rid] = m.encode_tape(_j1_full_route(rid), 719, c)
        return cand[rid]
    table_pick = TABLE.get(tuple(shops[:2]), 0)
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
    best, bestv = cur, None
    for rid in [cur] + [r for r in sorted(cands) if r != cur]:
        if _t.time() - t0 > J1_BUDGET and bestv is not None: break
        v = value(rid)
        if bestv is None or v > bestv: best, bestv = rid, v
    try: m.set_shop_schedule([])
    except Exception: pass
    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best, 'cands': len(cands), 'value': bestv, 'secs': round(_t.time() - t0, 3)})
    return best, _J1['repicks'][-1]


'''
assert old in s; s = s.replace(old, new, 1)
old2 = "    if TOM and step >= TOM_STEP and not _state.get('tom_done'):\n"
new2 = ("    if J1C and step in J1C_STEPS and _state.get('day6') and not _state.get('tom') and not _state.get('day27'):\n"
        "        try:\n            r2, info = _j1c_repick(obs, step)\n            if r2 != _state['route'] and r2 not in NOSWITCH or (r2 != _state['route'] and r2 in NOSWITCH): _state['route'] = r2\n"
        "        except Exception: pass\n" + old2)
assert old2 in s; s = s.replace(old2, new2, 1)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: J1C added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"J1 = os.environ.get('VT7_J1'\"):\n"
new3 = ("    elif ln.startswith(\"J1C = os.environ.get('VT7_J1C'\"):\n        out.append('J1C = %s' % ('True' if flags.get('J1C', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"J1C_STEPS = [int(x) for x in os.environ.get('VT7_J1C_STEPS'\"):\n        out.append('J1C_STEPS = %r' % [int(x) for x in flags.get('J1C_STEPS', '216,288,360').split(',') if x])\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: J1C flags')
