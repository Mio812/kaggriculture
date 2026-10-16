# 时段分解: 天梯 19 局, 对 d12-14 与 d27-29 两个窗口, 分解我方 vs 对方: 收割次数(按作物/动物)、种植次数、在产格数、雇工数、卖出收入(按物品, 用 market 动作与到账估算)
import json, glob, os, statistics as st, collections
WIN = {'d18-20': range(18, 21), 'd21-23': range(21, 24), 'd24-26': range(24, 27), 'd27-29': range(27, 30)}
agg = {k: {s: collections.Counter() for s in ('me', 'op')} for k in WIN}
n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55977538/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for wk, days in WIN.items():
        for d in days:
            for h in range(24):
                t = d * 24 + h
                if t + 1 >= len(steps): continue
                obs = steps[t][0]['observation']; farms = obs['farms']
                for s, seat in (('me', me), ('op', 1 - me)):
                    A = steps[t + 1][seat].get('action') or {}
                    acts = [A.get('farmer')] + list(A.get('hands') or [])
                    tiles = farms[seat]['tiles']
                    units = [tuple(farms[seat]['farmer'])] + [tuple(x) for x in (farms[seat].get('hands') or [])]
                    for ui, ac in enumerate(acts):
                        if not ac or not isinstance(ac, list): continue
                        k = ac[0]
                        if k == 'HARVEST' and ui < len(units):
                            ux, uy = units[ui]; tt = tiles[uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                            lab = (tt.get('crop') or tt.get('animal') or '?') if isinstance(tt, dict) else '?'
                            agg[wk][s]['HARV_' + str(lab)] += 1
                        elif k == 'PLANT': agg[wk][s]['PLANT_' + str(ac[1])] += 1
                        elif k in ('WATER', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'PASS'): agg[wk][s][k] += 1
                        elif k in ('NORTH', 'SOUTH', 'EAST', 'WEST'): agg[wk][s]['MOVE'] += 1
                    for mo in (A.get('market') or []):
                        if mo and mo[0] == 'SELL':
                            try: q = int(mo[2])
                            except Exception: q = 0
                            agg[wk][s]['SELL_' + str(mo[1])] += q
                    if h == 0:
                        agg[wk][s]['hands'] += len(farms[seat].get('hands') or [])
                        for row in tiles:
                            for tt in row:
                                if isinstance(tt, dict):
                                    if tt.get('kind') == 'PLANT': agg[wk][s]['tiles_' + str(tt.get('crop'))] += 1
                                    elif tt.get('animal'): agg[wk][s]['tiles_' + str(tt.get('animal'))] += 1
                    # 到账: 钱增量(仅正的, 粗略 = 卖出到账 − 支出)
                    m0 = farms[seat]['money']; m1 = steps[t + 1][0]['observation']['farms'][seat]['money']
                    agg[wk][s]['money_delta'] += (m1 - m0)
print('局数', n, '(每格 = 每局均值)')
keys = ['money_delta', 'hands', 'PASS', 'MOVE', 'WATER', 'FERTILIZE', 'FEED', 'CARE', 'HARV_STRAWBERRY', 'HARV_WHEAT', 'HARV_MELON', 'HARV_COW', 'HARV_SHEEP', 'HARV_GOOSE', 'PLANT_STRAWBERRY', 'PLANT_WHEAT', 'PLANT_MELON', 'tiles_STRAWBERRY', 'tiles_WHEAT', 'tiles_MELON', 'tiles_COW', 'tiles_SHEEP', 'tiles_GOOSE', 'SELL_STRAWBERRY', 'SELL_WHEAT', 'SELL_MELON', 'SELL_MILK', 'SELL_WOOL', 'SELL_EGG']
for wk in ('d18-20', 'd21-23', 'd24-26', 'd27-29'):
    print('== 窗口', wk, '(3 天) 我 | 对 :', '  '.join('%s %.0f|%.0f' % (k.replace('HARV_', 'H_').replace('tiles_', 'T_').replace('SELL_', 'S_').replace('PLANT_', 'P_'), agg[wk]['me'][k] / n, agg[wk]['op'][k] / n) for k in keys))
