# 天梯回放: 莓产出夜施肥覆盖 按 6 天段 + 当日 h0 仓肥 + 当日卖肥 (我 | 对)
import json, glob, collections, sys
SUBS = sys.argv[1:] or ['55963377']
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for SUB in SUBS:
    for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
        rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
        for d in range(30):
            t0 = d * 24
            if t0 + 23 >= len(steps): break
            for s, seat in (('me', me), ('op', 1 - me)):
                b = 'd%02d' % (d // 6 * 6)
                shed0 = ((steps[t0][seat]['observation'].get('private') or {}).get('shed') or {}).get('FERTILIZER', 0)
                sold = 0; fert_acts = 0
                for h in range(24):
                    A = (steps[t0 + h + 1][seat].get('action') or {}) if t0 + h + 1 < len(steps) else {}
                    for mo in (A.get('market') or []):
                        if mo and len(mo) >= 3 and mo[0] == 'SELL' and mo[1] == 'FERTILIZER':
                            try: sold += int(mo[2])
                            except Exception: pass
                    for ac in [A.get('farmer')] + list(A.get('hands') or []):
                        if ac and ac[0] == 'FERTILIZE': fert_acts += 1
                tiles = steps[t0 + 22][0]['observation']['farms'][seat]['tiles']
                pn = 0; pf = 0
                for row in tiles:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                            age = d - tt.get('planted_day', d)
                            if age in (9, 11, 13, 15):
                                pn += 1
                                if tt.get('fertilized_until_day', -1) >= d: pf += 1
                C[s]['pn_' + b] += pn; C[s]['pf_' + b] += pf; C[s]['shed0_' + b] += shed0; C[s]['sold_' + b] += min(sold, 60); C[s]['fa_' + b] += fert_acts; C[s]['days_' + b] += 1
                if pn > pf and shed0 >= (pn - pf): C[s]['miss_with_stock_' + b] += (pn - pf)
                if pn > pf: C[s]['miss_' + b] += (pn - pf)
print('sub %s %d 局: 莓产出夜 施肥覆盖 (我 | 对) 按 6 天段: 产出夜/局 覆盖率 | 缺肥夜中 h0 仓肥够的占比 | h0 仓肥均值 | 日施肥动作' % ('+'.join(SUBS), n))
for b0 in range(6, 30, 6):
    b = 'd%02d' % b0; r = []
    for s in ('me', 'op'):
        c = C[s]; days = max(1, c['days_' + b])
        r.append('%5.1f %4.0f%% | %4.0f%% | %5.1f | %4.1f' % (c['pn_' + b] / n, 100 * c['pf_' + b] / max(1, c['pn_' + b]), 100 * c['miss_with_stock_' + b] / max(1, c['miss_' + b]), c['shed0_' + b] / days, c['fa_' + b] / days))
    print('  %s  %s  ||  %s' % (b, r[0], r[1]))
