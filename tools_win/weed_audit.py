import json, glob, collections
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0; TL = {s: collections.Counter() for s in ('me', 'op')}
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55963377/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    prev = {}
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); farms = steps[t][0]['observation']['farms']
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
            units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                if ac and ac[0] == 'DIG': C[s]['dig'] += 1
            if h == 0:
                for y, row in enumerate(tiles):
                    for x, tt in enumerate(row):
                        isw = isinstance(tt, dict) and tt.get('kind') == 'WEED'
                        if isw:
                            TL[s][d] += 1
                            p = prev.get((s, x, y))
                            if p is None or p == 'nonweed_empty': C[s]['weed_from_empty_or_new'] += 1
                            elif p == 'plant': C[s]['weed_from_dead_crop'] += 1
                            elif p == 'weed': C[s]['weed_persist'] += 1
                        prev[(s, x, y)] = 'weed' if isw else ('plant' if isinstance(tt, dict) and tt.get('kind') == 'PLANT' else 'nonweed_empty')
print('天梯 %d 局 每局均值 (我 | 对): DIG %.1f | %.1f   杂草格日 来自死株 %.1f | %.1f  新生/空地 %.1f | %.1f  滞留 %.1f | %.1f' % (n, C['me']['dig'] / n, C['op']['dig'] / n, C['me']['weed_from_dead_crop'] / n, C['op']['weed_from_dead_crop'] / n, C['me']['weed_from_empty_or_new'] / n, C['op']['weed_from_empty_or_new'] / n, C['me']['weed_persist'] / n, C['op']['weed_persist'] / n))
print('h0 杂草格数 逐日(我|对): ' + ' '.join('d%d %.1f|%.1f' % (d, TL['me'][d] / n, TL['op'][d] / n) for d in range(0, 30, 2)))
