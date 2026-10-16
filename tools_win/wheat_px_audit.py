import json, glob, collections, sys
SUB = sys.argv[1] if len(sys.argv) > 1 else '55974501'
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24); o = steps[t][0]['observation']; farms = o['farms']; px = float(((o.get('market') or {}).get('prices') or {}).get('WHEAT', 0))
        for s, seat in (('me', me), ('op', 1 - me)):
            f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
            units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
            for mo in (A.get('market') or []):
                if not mo or len(mo) < 3: continue
                try: q = int(mo[2])
                except Exception: q = 0
                if mo[1] == 'WHEAT' and mo[0] in ('SELL', 'BUY_PRODUCT'):
                    k = 'sell' if mo[0] == 'SELL' else 'buy'; C[s][k + '_q'] += q; C[s][k + '_pxq'] += q * px; C[s][k + '_q_d%02d' % (d // 6 * 6)] += q; C[s][k + '_pxq_d%02d' % (d // 6 * 6)] += q * px
            for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                if ac and ac[0] == 'HARVEST' and ui < len(units):
                    ux, uy = units[ui]; tt = tiles[uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                    if isinstance(tt, dict) and tt.get('crop') == 'WHEAT':
                        age = d - tt.get('planted_day', d); yu = tt.get('yield_units', 0)
                        C[s]['wh_n'] += 1; C[s]['wh_yu'] += yu; C[s]['wh_age%d' % min(age, 6)] += 1; C[s]['wh_yu%d' % min(yu, 5)] += 1
                        if tt.get('fertilized_until_day', -1) >= d: C[s]['wh_fert'] += 1
print('sub %s %d 局 (我 | 对)' % (SUB, n))
for s in ('me', 'op'):
    c = C[s]
    print('  %s 麦 买 %5.0f 单位 均价 %5.1f | 卖 %5.0f 单位 均价 %5.1f' % (s, c['buy_q'] / n, c['buy_pxq'] / max(1, c['buy_q']), c['sell_q'] / n, c['sell_pxq'] / max(1, c['sell_q'])))
    print('     按 6 天段 买(单位@均价)/卖: ' + '  '.join('d%02d 买%3.0f@%2.0f 卖%3.0f@%2.0f' % (b, c['buy_q_d%02d' % b] / n, c['buy_pxq_d%02d' % b] / max(1, c['buy_q_d%02d' % b]), c['sell_q_d%02d' % b] / n, c['sell_pxq_d%02d' % b] / max(1, c['sell_q_d%02d' % b])) for b in range(0, 30, 6)))
    print('     麦收割 %d 次 均 %.2f 单位, 施肥中 %.0f%%; 收割龄分布 ' % (c['wh_n'] / n, c['wh_yu'] / max(1, c['wh_n']), 100 * c['wh_fert'] / max(1, c['wh_n'])) + ' '.join('a%d %.0f%%' % (a, 100 * c['wh_age%d' % a] / max(1, c['wh_n'])) for a in range(1, 7)) + ' | 单位分布 ' + ' '.join('y%d %.0f%%' % (y, 100 * c['wh_yu%d' % y] / max(1, c['wh_n'])) for y in range(1, 6)))
