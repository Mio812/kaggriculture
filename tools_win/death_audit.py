import json, glob, collections
D = {s: collections.Counter() for s in ('me', 'op')}; U = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    prev = {}
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); farms = steps[t][0]['observation']['farms']
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
            for ac in [A.get('farmer')] + list(A.get('hands') or []):
                if ac and ac[0] == 'DIG': D[s]['dig_d%02d' % (d // 6 * 6)] += 1
            if h == 0:
                for y, row in enumerate(tiles):
                    for x, tt in enumerate(row):
                        p = prev.get((s, x, y))
                        if isinstance(tt, dict) and tt.get('kind') == 'WEED' and p and p[0] == 'PLANT':
                            crop, age, yu = p[1], p[2], p[3]
                            D[s]['dead_%s' % crop[:3]] += 1
                            if crop == 'STRAWBERRY': D[s]['dead_STR_age%s' % ('<=15' if age <= 15 else '>15')] += 1
                            D[s]['dead_d%02d' % (d // 6 * 6)] += 1
                        prev[(s, x, y)] = ('PLANT', tt.get('crop'), d - tt.get('planted_day', d), tt.get('yield_units', 0)) if isinstance(tt, dict) and tt.get('kind') == 'PLANT' else ('X',)
            if h == 22:
                for row in tiles:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('animal'):
                            U[s]['an_d%02d' % (d // 6 * 6)] += 1
                            if not tt.get('cared_today'): U[s]['uncared_d%02d' % (d // 6 * 6)] += 1
                            if not tt.get('fed_today'): U[s]['unfed_d%02d' % (d // 6 * 6)] += 1
print('天梯 %d 局 每局均值 (我 | 对)' % n)
keys = sorted(set(D['me']) | set(D['op']))
for k in keys: print('  %-16s %6.1f | %6.1f' % (k, D['me'][k] / n, D['op'][k] / n))
print('  未照料率 / 未喂率 按 6 天段:')
for b in range(0, 30, 6):
    k = 'd%02d' % b
    print('   %s 未照料 %5.1f%% | %5.1f%%   未喂 %5.1f%% | %5.1f%%   (畜日 %.0f | %.0f)' % (k, 100 * U['me']['uncared_' + k] / max(1, U['me']['an_' + k]), 100 * U['op']['uncared_' + k] / max(1, U['op']['an_' + k]), 100 * U['me']['unfed_' + k] / max(1, U['me']['an_' + k]), 100 * U['op']['unfed_' + k] / max(1, U['op']['an_' + k]), U['me']['an_' + k] / n, U['op']['an_' + k] / n))
