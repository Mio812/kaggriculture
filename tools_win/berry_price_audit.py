# 天梯回放: 莓成交(仓差, 双方都不买莓 ⇒ 可靠)按 3 天窗的件数与当时价; 卖进崩盘(<$80)的份额 (我 | 对)
import json, glob, collections, sys
SUBS = sys.argv[1:] or ['55977538', '55974501']
SHED = {(4, 4), (4, 5), (5, 4), (5, 5)}
U = {s: collections.Counter() for s in ('me', 'op')}; R = {s: collections.Counter() for s in ('me', 'op')}; LOW = {s: 0 for s in ('me', 'op')}; TOT = {s: 0 for s in ('me', 'op')}; n = 0
for SUB in SUBS:
    for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
        rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []; steps = rep['steps']
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
        for t in range(len(steps) - 1):
            d, h = divmod(t, 24); o0 = steps[t][0]['observation']; o1 = steps[t + 1][0]['observation']
            px0 = float(((o0.get('market') or {}).get('prices') or {}).get('STRAWBERRY', 0)); px1 = float(((o1.get('market') or {}).get('prices') or {}).get('STRAWBERRY', 0))
            for s, seat in (('me', me), ('op', 1 - me)):
                p0 = steps[t][seat]['observation'].get('private') or {}; p1 = steps[t + 1][seat]['observation'].get('private') or {}
                sh0 = (p0.get('shed') or {}).get('STRAWBERRY', 0); sh1 = (p1.get('shed') or {}).get('STRAWBERRY', 0); invs = p0.get('inventories') or []
                A = steps[t + 1][seat].get('action') or {}; acts = [A.get('farmer')] + list(A.get('hands') or [])
                fm = o0['farms'][seat]; units = [tuple(fm['farmer'])] + [tuple(x) for x in (fm.get('hands') or [])]
                drops = 0
                for ui, ac in enumerate(acts):
                    if ac and ac[0] == 'DROP' and ui < len(units) and units[ui] in SHED and ui < len(invs) and invs[ui]: drops += (invs[ui] or {}).get('STRAWBERRY', 0)
                night = sum((iv or {}).get('STRAWBERRY', 0) for iv in invs) if h == 23 else 0
                sold = sh0 + drops + night - sh1
                if sold > 0:
                    pr = (px0 + px1) / 2.0; w = 'd%02d' % (d // 3 * 3); U[s][w] += sold; R[s][w] += sold * pr; TOT[s] += sold
                    if pr < 80: LOW[s] += sold
print('sub %s %d 局: 莓成交 按 3 天窗 件@均价 (我 | 对)' % ('+'.join(SUBS), n))
print('  ' + '  '.join('%s %3.0f@%3.0f|%3.0f@%3.0f' % (w, U['me'][w] / n, R['me'][w] / max(1, U['me'][w]), U['op'][w] / n, R['op'][w] / max(1, U['op'][w])) for w in sorted(set(U['me']) | set(U['op']))))
print('  总件 %.0f|%.0f, 卖进 <$80 的份额 %.0f%%|%.0f%%, 莓总收入 %.0f|%.0f' % (TOT['me'] / n, TOT['op'] / n, 100 * LOW['me'] / max(1, TOT['me']), 100 * LOW['op'] / max(1, TOT['op']), sum(R['me'].values()) / n, sum(R['op'].values()) / n))
