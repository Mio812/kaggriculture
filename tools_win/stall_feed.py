# 天梯 19 局: 喂/照料「产量已封顶(yield_units >= max_held)」动物的次数, 与封顶动物日数; 我 vs 对
import json, glob, collections
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); farms = steps[t][0]['observation']['farms']
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            A = steps[t + 1][seat].get('action') or {}
            for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                if not ac or ui >= len(units) or ac[0] not in ('FEED', 'CARE', 'HARVEST'): continue
                ux, uy = units[ui]; tt = tiles[uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                if isinstance(tt, dict) and tt.get('animal'):
                    yu = tt.get('yield_units', 0); mx = MAXH.get(tt['animal'], 6)
                    C[s][ac[0]] += 1
                    if ac[0] in ('FEED', 'CARE') and yu >= mx: C[s][ac[0] + '_stalled'] += 1
                    if ac[0] == 'HARVEST': C[s]['harv_units'] += yu
            if h == 12:
                for row in tiles:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('animal'):
                            C[s]['animal_days'] += 1
                            if tt.get('yield_units', 0) >= MAXH.get(tt['animal'], 6): C[s]['stalled_days'] += 1
print('天梯 %d 局 每局均值 (我 | 对):' % n)
for k in ('FEED', 'FEED_stalled', 'CARE', 'CARE_stalled', 'HARVEST', 'harv_units', 'animal_days', 'stalled_days'):
    print('  %-14s %7.1f | %7.1f' % (k, C['me'][k] / n, C['op'][k] / n))
