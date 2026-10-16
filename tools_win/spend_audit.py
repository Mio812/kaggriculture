# 支出构成(下单口径; BUY 单基本成交): 种子按作物 / 畜 / 地 / 买麦 / 买肥 / 雇工   (我 | 对)
import json, glob, collections, sys
SUB = sys.argv[1] if len(sys.argv) > 1 else '55977538'
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
    rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []; steps = rep['steps']
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
    for t in range(len(steps) - 1):
        d = t // 24
        for s, seat in (('me', me), ('op', 1 - me)):
            A = steps[t + 1][seat].get('action') or {}
            for mo in (A.get('market') or []):
                if not mo or len(mo) < 2: continue
                q = 0
                if len(mo) >= 3:
                    try: q = int(mo[2])
                    except Exception: q = 0
                if mo[0] == 'BUY_SEED': C[s]['seed_' + str(mo[1])] += q; C[s]['seed_%s_d%02d' % (str(mo[1])[:2], d // 6 * 6)] += q
                elif mo[0] == 'BUY_ANIMAL': C[s]['animal_' + str(mo[1])] += q
                elif mo[0] == 'BUY_LAND': C[s]['land'] += 1
                elif mo[0] == 'BUY_PRODUCT': C[s]['buy_' + str(mo[1])] += q
                elif mo[0] == 'HIRE': C[s]['hire'] += q if q else 1
print('sub %s %d 局 每局均值 下单件数 (我 | 对)' % (SUB, n))
keys = sorted(set(k for s in C for k in C[s] if '_d' not in k))
for k in keys: print('  %-20s %7.1f | %7.1f' % (k, C['me'][k] / n, C['op'][k] / n))
print('  麦种按 6 天段: ' + '  '.join('d%02d %.0f|%.0f' % (b, C['me']['seed_WH_d%02d' % b] / n, C['op']['seed_WH_d%02d' % b] / n) for b in range(0, 30, 6)))
print('  莓种按 6 天段: ' + '  '.join('d%02d %.0f|%.0f' % (b, C['me']['seed_ST_d%02d' % b] / n, C['op']['seed_ST_d%02d' % b] / n) for b in range(0, 30, 6)))
