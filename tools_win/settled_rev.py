# 结算口径的按物品收入与实现价: sold_t = shed_t + drops_t - pickups_t - shed_{t+1}(卖单在单位动作后结算; 夜间入库只增不减, 跨夜步跳过), 价 ≈ (px_t + px_{t+1})/2   (我 | 对)
import json, glob, collections, sys
SUB = sys.argv[1] if len(sys.argv) > 1 else '55977538'
ITEMS = ['STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG', 'FERTILIZER']
U = {s: collections.Counter() for s in ('me', 'op')}; R = {s: collections.Counter() for s in ('me', 'op')}; RB = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
    rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []; steps = rep['steps']
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24)
        o0 = steps[t][0]['observation']; o1 = steps[t + 1][0]['observation']
        px0 = (o0.get('market') or {}).get('prices') or {}; px1 = (o1.get('market') or {}).get('prices') or {}
        for s, seat in (('me', me), ('op', 1 - me)):
            p0 = steps[t][seat]['observation'].get('private') or {}; p1 = steps[t + 1][seat]['observation'].get('private') or {}
            sh0 = p0.get('shed') or {}; sh1 = p1.get('shed') or {}; invs = p0.get('inventories') or []
            A = steps[t + 1][seat].get('action') or {}; acts = [A.get('farmer')] + list(A.get('hands') or [])
            f_ = o0['farms'][seat]; units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            SHED = {(4, 4), (4, 5), (5, 4), (5, 5)}
            drops = collections.Counter(); picks = collections.Counter()
            for ui, ac in enumerate(acts):
                if not ac or ui >= len(units): continue
                if ac[0] == 'DROP' and units[ui] in SHED and ui < len(invs) and invs[ui]:
                    for it, q in invs[ui].items(): drops[it] += q
                if ac[0] == 'PICKUP' and len(ac) >= 3 and units[ui] in SHED:
                    try: picks[str(ac[1])] += int(ac[2])
                    except Exception: pass
            night = collections.Counter()
            if h == 23:
                for iv in invs:
                    for it, q in (iv or {}).items(): night[it] += q
            for it in ITEMS:
                sold = sh0.get(it, 0) + drops[it] + night[it] - picks[it] - sh1.get(it, 0)
                if sold > 0:
                    pr = (float(px0.get(it, 0)) + float(px1.get(it, 0))) / 2.0
                    U[s][it] += sold; R[s][it] += sold * pr; RB[s][(it, d // 6 * 6)] += sold * pr
print('sub %s %d 局 结算口径 每局均值 (我 | 对): 单位 | 实现价 | 收入' % (SUB, n))
tot = {'me': 0, 'op': 0}
for it in ITEMS:
    a, b = U['me'][it], U['op'][it]; tot['me'] += R['me'][it]; tot['op'] += R['op'][it]
    print('  %-10s %6.0f|%6.0f  $%5.1f|$%5.1f  %7.0f|%7.0f  差 %+6.0f' % (it, a / n, b / n, R['me'][it] / max(1, a), R['op'][it] / max(1, b), R['me'][it] / n, R['op'][it] / n, (R['me'][it] - R['op'][it]) / n))
print('  合计收入 %.0f | %.0f' % (tot['me'] / n, tot['op'] / n))
print('  按 6 天段收入差(我−对): ' + '  '.join('d%02d %+6.0f' % (b, sum(RB['me'][(it, b)] - RB['op'][(it, b)] for it in ITEMS) / n) for b in range(0, 30, 6)))
for it in ('STRAWBERRY', 'MILK', 'WOOL', 'WHEAT'):
    print('  %-10s 段收入 我|对: ' % it + '  '.join('d%02d %5.0f|%5.0f' % (b, RB['me'][(it, b)] / n, RB['op'][(it, b)] / n) for b in range(0, 30, 6)))
