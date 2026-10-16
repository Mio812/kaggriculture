import json, glob, collections, statistics as st
C = collections.defaultdict(collections.Counter); PX = collections.defaultdict(list); n = 0
for sub in ('55963377', '55974501', '55972939', '55973463', '55977538'):
    for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub)):
        rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []; steps = rep['steps']
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
        opp = 1 - me; used = False
        for t in range(len(steps) - 1):
            d, h = divmod(t, 24)
            if h == 12:
                px = (steps[t][0]['observation'].get('market') or {}).get('prices') or {}
                for it in ('CARROT', 'TOMATO'): PX[(it, d // 6 * 6)].append(float(px.get(it, 0)))
            A = steps[t + 1][opp].get('action') or {}
            f_ = steps[t][0]['observation']['farms'][opp]; units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                if not ac: continue
                if ac[0] == 'PLANT' and ac[1] in ('CARROT', 'TOMATO'): C[ac[1]]['plant'] += 1; C[ac[1]]['plant_d%02d' % (d // 6 * 6)] += 1; used = True
                if ac[0] == 'HARVEST' and ui < len(units):
                    ux, uy = units[ui]; tt = f_['tiles'][uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                    if isinstance(tt, dict) and tt.get('crop') in ('CARROT', 'TOMATO'): C[tt['crop']]['harv'] += 1; C[tt['crop']]['harv_units'] += tt.get('yield_units', 0); C[tt['crop']]['age%d' % min(12, d - tt.get('planted_day', d))] += 1
        if used: C['games']['used'] += 1
print('对手 %d 局: 种过胡萝卜/番茄的局 %d' % (n, C['games']['used']))
for crop in ('CARROT', 'TOMATO'):
    c = C[crop]; print('  %s 种下 %d 次(%.1f/局), 收割 %d 次 共 %d 单位(%.2f/次); 种植日段 %s; 收割龄 %s' % (crop, c['plant'], c['plant'] / n, c['harv'], c['harv_units'], c['harv_units'] / max(1, c['harv']), {k: v for k, v in c.items() if k.startswith('plant_d')}, {k: v for k, v in c.items() if k.startswith('age')}))
    print('     中位价 ' + ' '.join('d%02d %4.0f' % (b, st.median(PX[(crop, b)])) for b in range(0, 30, 6)))
