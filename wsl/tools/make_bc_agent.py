# 核心测试(0903): 把 BC 单位动作模型闭环当派工器(计划层/市场层不动), 生成 dev/vN12bc.py(本地测试, 依赖 torch + /mnt/d/kaggle/data/bc/unit_mlp.pt)
# 规则: 每小时先算所有单位的模型动作; 若该动作在当前格合法(WATER/HARVEST/... 的前置条件 + 移动不越界), 就用它; 否则该单位回落到拍卖. 带参动作: PLANT_x 需有种子; PICKUP_x 在仓格且仓有货(数量按原逻辑上限)
import re
SRC = '/home/mio/kaggriculture/dev/vN12p.py'; DST = '/home/mio/kaggriculture/dev/vN12bc.py'
s = open(SRC, encoding='utf-8').read()
HOOK_IMPORT = '''
import numpy as _np, torch as _torch, sys as _sys
_sys.path.insert(0, '/home/mio/kaggriculture/tools')
import extract_unit_data as _EX
from train_unit_policy import MLP as _MLP, CLASSES as _CLASSES
_ck = _torch.load('/mnt/d/kaggle/data/bc/unit_mlp.pt', map_location='cpu'); _BC = _MLP(_ck['f']); _BC.load_state_dict(_ck['state']); _BC.eval()
_BC_MODE = 1
def _bc_features(obs, seat):
    f = obs['farms'][seat]; priv = obs.get('private') or {}; day = obs['day']; hour = obs['hour']; tiles = f['tiles']
    shed = priv.get('shed') or {}; seeds = priv.get('seeds') or {}; invs = priv.get('inventories') or []
    px = (obs.get('market') or {}).get('prices') or {}; shops = (obs.get('town') or {}).get('unlocked_shops') or []
    g = [day / 30.0, hour / 24.0, min(1.0, float(f.get('money', 0)) / 100000.0), len(f.get('hands', [])) / 13.0, len(f.get('unlocked_quadrants') or []) / 4.0]
    g += [min(1.0, shed.get(it, 0) / 50.0) for it in _EX.ITEMS] + [min(1.0, seeds.get(c, 0) / 40.0) for c in _EX.CROPS]
    g += [shops.count(s_) / 3.0 for s_ in _EX.SHOPS] + [min(2.0, float(px.get(it, _EX.BASE_PX[it])) / _EX.BASE_PX[it]) / 2.0 for it in _EX.ITEMS]
    g = _np.array(g, dtype=_np.float32)
    def summ(tl):
        c = _np.zeros(8, dtype=_np.float32)
        for row in tl:
            for tt in row:
                if isinstance(tt, dict):
                    if tt.get('kind') == 'PLANT': c[{'STRAWBERRY': 0, 'WHEAT': 1, 'MELON': 2}.get(tt.get('crop'), 3)] += 1
                    elif tt.get('animal') in _EX.ANIMALS: c[4 + _EX.ANIMALS.index(tt['animal'])] += 1
                    elif tt.get('kind') == 'WEED': c[7] += 1
        return _np.minimum(1.0, c / 40.0)
    mine = summ(tiles); farms = obs['farms']
    opp = summ(farms[1 - seat]['tiles']) if len(farms) > 1 and farms[1 - seat] else _np.zeros(8, dtype=_np.float32)
    R = _EX.R; n = 10
    grid = _np.zeros((n, n, _EX.TILE_F), dtype=_np.float32)
    for y in range(n):
        for x in range(n): grid[y, x] = _EX.tile_vec(tiles[y][x], day)
    pad = _np.zeros((n + 2 * R, n + 2 * R, _EX.TILE_F), dtype=_np.float32); pad[:, :, 1] = 1.0; pad[R:R + n, R:R + n] = grid
    units = [tuple(f['farmer'])] + [tuple(h) for h in (f.get('hands') or [])]
    X = []
    for ui, pos in enumerate(units):
        x0, y0 = int(pos[0]), int(pos[1]); win = pad[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1].reshape(-1)
        inv = invs[ui] if ui < len(invs) and isinstance(invs[ui], dict) else {}
        u = _np.array([x0 / 9.0, y0 / 9.0, 1.0 if ui == 0 else 0.0, (abs(x0 - 4) + abs(y0 - 4)) / 10.0, ui / 13.0] + [min(1.0, inv.get(it, 0) / 10.0) for it in _EX.ITEMS] + [min(1.0, inv.get(an, 0)) for an in _EX.ANIMALS], dtype=_np.float32)
        X.append(_np.concatenate([win, u, g, mine, opp]))
    with _torch.no_grad(): logits = _BC(_torch.tensor(_np.stack(X)))
    return units, logits.numpy()
'''
assert s.count('_LAST = {}') == 1
s = s.replace('_LAST = {}', '_LAST = {}' + HOOK_IMPORT, 1)
# 在拍卖前插入: 用模型给单位定动作(合法才用), 其余回落拍卖
anchor = "    free_units = set(range(n_units))\n"
assert s.count(anchor) == 1
HOOK = '''    if _BC_MODE:
        _units_bc, _logits = _bc_features(obs, p)
        _order = _np.argsort(-_logits, axis=1)
        for ui in range(n_units):
            if ops[ui] is not None: continue
            ux, uy = units[ui]; t_ = tiles[uy][ux]; inv_ = inv_of[ui]
            for ci in _order[ui][:4]:
                c = _CLASSES[int(ci)]; act = None
                if c == 'PASS': act = ['PASS']
                elif c in ('NORTH', 'SOUTH', 'EAST', 'WEST'):
                    nx, ny = ux + {'EAST': 1, 'WEST': -1}.get(c, 0), uy + {'SOUTH': 1, 'NORTH': -1}.get(c, 0)
                    if 0 <= nx < 10 and 0 <= ny < 10 and tiles[ny][nx] != 'LOCKED': act = [c]
                elif c == 'WATER' and isinstance(t_, dict) and t_.get('kind') == 'PLANT' and not t_.get('watered_today'): act = ['WATER']
                elif c == 'HARVEST' and isinstance(t_, dict) and ((t_.get('kind') == 'PLANT' and (t_.get('yield_units', 0) > 0 or (t_.get('crop') in ('WHEAT', 'MELON') and (ux, uy) in crops_harvest))) or (t_.get("animal") and t_.get('yield_units', 0) > 0)): act = ['HARVEST']
                elif c == 'FERTILIZE' and isinstance(t_, dict) and t_.get('kind') == 'PLANT' and inv_.get('FERTILIZER', 0) > 0 and t_.get('fertilized_until_day', -1) < day: act = ['FERTILIZE']
                elif c == 'FEED' and isinstance(t_, dict) and t_.get('animal') and not t_.get('fed_today') and inv_.get('WHEAT', 0) > 0 and day > 0: act = ['FEED']
                elif c == 'CARE' and isinstance(t_, dict) and t_.get('animal') and not t_.get('cared_today'): act = ['CARE']
                elif c == 'COLLECT_FERTILIZER' and isinstance(t_, dict) and t_.get('animal') and t_.get('fertilizer_available'): act = ['COLLECT_FERTILIZER']
                elif c == 'DROP' and (ux, uy) in SHED and sum(v for k_, v in inv_.items() if k_ not in ('COW', 'SHEEP', 'GOOSE')) > 0: act = ['DROP']
                elif c.startswith('PLANT_') and t_ is None and (ux, uy) not in SHED and seeds.get(c[6:], 0) > 0 and (ux, uy) not in claimed: act = ['PLANT', c[6:]]; claimed.add((ux, uy)); pools['PLANT_' + c[6:]] = pools.get('PLANT_' + c[6:], 0) - 1
                elif c == 'PICKUP_WHEAT' and (ux, uy) in SHED and pools.get('WHEAT', 0) > 0 and inv_.get('WHEAT', 0) == 0: k_ = min(int(_V['wheat_k']), pools['WHEAT']); act = ['PICKUP', 'WHEAT', k_]; pools['WHEAT'] -= k_
                elif c == 'PICKUP_FERTILIZER' and (ux, uy) in SHED and pools.get('FERT', 0) > 0 and inv_.get('FERTILIZER', 0) == 0: k_ = min(int(_V['fert_take']), pools['FERT']); act = ['PICKUP', 'FERTILIZER', k_]; pools['FERT'] -= k_
                if act is not None:
                    ops[ui] = act; _LAST[ui] = ('BC:' + c, (ux, uy)); free_units.discard(ui)
                    for x_ in tasks:
                        if x_.get('tile') == (ux, uy) and x_['kind'] == (c if c in ('WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER') else None): x_['taken'] = True
                    break
'''
s = s.replace(anchor, anchor + HOOK, 1)
s = s.replace('# vN12p =', '# vN12bc = vN12p + BC 单位模型闭环派工(合法才用, 否则拍卖)\n# vN12p =', 1)
open(DST, 'w', encoding='utf-8').write(s)
import ast; ast.parse(s); print('vN12bc.py written')
