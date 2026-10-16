import json, glob, collections, statistics as st
U = {s: collections.Counter() for s in ('me', 'op')}; PX = collections.defaultdict(list); n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); o = steps[t][0]['observation']; farms = o['farms']
        if h == 12:
            px = (o.get('market') or {}).get('prices') or {}
            for it in ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'WHEAT', 'FERTILIZER'): PX[(it, d // 6 * 6)].append(float(px.get(it, 0)))
        if h == 22:
            for s, seat in (('me', me), ('op', 1 - me)):
                for row in farms[seat]['tiles']:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('animal'):
                            sp = tt['animal']; b = 'd%02d' % (d // 6 * 6)
                            U[s][(sp, b, 'n')] += 1
                            if not tt.get('cared_today'): U[s][(sp, b, 'uncared')] += 1
                            if not tt.get('fed_today'): U[s][(sp, b, 'unfed')] += 1
                            if tt.get('yield_units', 0) >= {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}[sp]: U[s][(sp, b, 'stalled')] += 1
print('天梯 %d 局: 未照料率 按物种×6天段 (我 | 对), 括号 = 畜日/局' % n)
for sp in ('COW', 'SHEEP', 'GOOSE'):
    row = []
    for b0 in range(0, 30, 6):
        b = 'd%02d' % b0; a = U['me'][(sp, b, 'n')]; c = U['op'][(sp, b, 'n')]
        row.append('%s %4.0f%%|%4.0f%% (%2.0f|%2.0f)' % (b, 100 * U['me'][(sp, b, 'uncared')] / max(1, a), 100 * U['op'][(sp, b, 'uncared')] / max(1, c), a / n, c / n))
    print('  %-6s ' % sp + '  '.join(row))
print('中位价 按 6 天段:')
for it in ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'WHEAT', 'FERTILIZER'):
    print('  %-10s ' % it + '  '.join('d%02d %5.0f' % (b0, st.median(PX[(it, b0)])) for b0 in range(0, 30, 6)))
