# vN12o 天梯 10 局: 麦流(买/卖/收/喂 单位) · 瓜种植日直方图 · 各窗中位价 · 走步/工作 按 6 天段 (我 | 对)
import json, glob, collections, statistics as st, sys
SUB = sys.argv[1] if len(sys.argv) > 1 else '55974501'
C = {s: collections.Counter() for s in ('me', 'op')}; PX = collections.defaultdict(list); n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); o = steps[t][0]['observation']; farms = o['farms']; b = 'd%02d' % (d // 6 * 6)
        if h == 12:
            px = (o.get('market') or {}).get('prices') or {}
            for it in ('MELON', 'WHEAT', 'STRAWBERRY', 'MILK', 'WOOL'): PX[(it, d // 4 * 4)].append(float(px.get(it, 0)))
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
            units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                if not ac: continue
                k = ac[0]
                if k in ('NORTH', 'SOUTH', 'EAST', 'WEST'): C[s]['move_' + b] += 1
                elif k == 'PASS': C[s]['pass_' + b] += 1
                else: C[s]['work_' + b] += 1
                if k == 'PLANT' and ac[1] == 'MELON': C[s]['melon_plant_d%02d' % (d // 2 * 2)] += 1
                if k == 'FEED': C[s]['wheat_fed'] += 1
                if k == 'HARVEST' and ui < len(units):
                    ux, uy = units[ui]; tt = tiles[uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                    if isinstance(tt, dict) and tt.get('crop') == 'WHEAT': C[s]['wheat_harv_units'] += tt.get('yield_units', 0); C[s]['wheat_harv'] += 1
                    if isinstance(tt, dict) and tt.get('crop') == 'MELON': C[s]['melon_harv_units'] += tt.get('yield_units', 0)
            for mo in (A.get('market') or []):
                if not mo: continue
                try: q = int(mo[2])
                except Exception: q = 0
                if mo[0] == 'SELL' and mo[1] == 'WHEAT': C[s]['wheat_sold'] += q
                if mo[0] == 'BUY_PRODUCT' and mo[1] == 'WHEAT': C[s]['wheat_bought'] += q
                if mo[0] == 'SELL' and mo[1] == 'MELON': C[s]['melon_sold'] += q
                if mo[0] == 'BUY_SEED' and mo[1] == 'MELON': C[s]['melon_seed'] += q
print('sub %s, %d 局 每局均值 (我 | 对)' % (SUB, n))
for k in ('wheat_harv', 'wheat_harv_units', 'wheat_bought', 'wheat_sold', 'wheat_fed', 'melon_seed', 'melon_harv_units', 'melon_sold'):
    print('  %-18s %7.1f | %7.1f' % (k, C['me'][k] / n, C['op'][k] / n))
print('  瓜种植日(每 2 天): ' + '  '.join('d%s %.1f|%.1f' % (k[-2:], C['me'][k] / n, C['op'][k] / n) for k in sorted(set(x for s in C for x in C[s] if x.startswith('melon_plant')))))
print('  走步/工作 按 6 天段: ' + '  '.join('%s %.2f|%.2f' % (b, C['me']['move_' + b] / max(1, C['me']['work_' + b]), C['op']['move_' + b] / max(1, C['op']['work_' + b])) for b in ('d00', 'd06', 'd12', 'd18', 'd24')))
print('  空转/局 按 6 天段: ' + '  '.join('%s %.0f|%.0f' % (b, C['me']['pass_' + b] / n, C['op']['pass_' + b] / n) for b in ('d00', 'd06', 'd12', 'd18', 'd24')))
for it in ('MELON', 'WHEAT', 'STRAWBERRY', 'MILK', 'WOOL'):
    print('  中位价 %-10s ' % it + ' '.join('d%02d %4.0f' % (b0, st.median(PX[(it, b0)])) for b0 in range(0, 30, 4)))
