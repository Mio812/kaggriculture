# 开局切分 d0-14 逐日: 金牌(gold_filtered 评分最高 N 席) vs 我方(q4+o10)
import csv, json, glob, collections, sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
rows = list(csv.DictReader(open('/mnt/d/kaggle/data/gold_pool/gold_filtered.csv')))
rows.sort(key=lambda r: -float(r['rating']))
gold = [(r['file'], int(r['seat'])) for r in rows[:N]]
ours = []
for sub in ('55977538', '55974501'):
    for f in glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub):
        rep = json.load(open(f)); names = rep['info'].get('TeamNames') or []
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); ours.append((f, me))
DAYS = list(range(0, 15))


def prof(items):
    P = collections.Counter(); n = 0
    for f, seat in items:
        try:
            rep = json.load(open(f))
        except Exception:
            continue
        n += 1; steps = rep['steps']; first_sale = {}
        for t in range(min(len(steps) - 1, 15 * 24)):
            d, h = divmod(t, 24); fm = steps[t][0]['observation']['farms'][seat]; A = steps[t + 1][seat].get('action') or {}
            if float(fm.get('money', 0)) < 50: P[('broke', d)] += 1
            for mo in (A.get('market') or []):
                if not mo or len(mo) < 2: continue
                q = 0
                if len(mo) >= 3:
                    try: q = int(mo[2])
                    except Exception: q = 0
                if mo[0] == 'BUY_ANIMAL': P[('buy_' + str(mo[1])[:2], d)] += q
                elif mo[0] == 'BUY_SEED': P[('seed_' + str(mo[1])[:2], d)] += q
                elif mo[0] == 'BUY_LAND': P[('land', d)] += 1
                elif mo[0] == 'BUY_PRODUCT' and str(mo[1]) == 'WHEAT': P[('buyW', d)] += q
                elif mo[0] == 'HIRE': P[('hire', d)] += 1
                elif mo[0] == 'SELL':
                    it = str(mo[1])
                    if it not in first_sale: first_sale[it] = d
            for ac in [A.get('farmer')] + list(A.get('hands') or []):
                if ac and ac[0] == 'PLANT': P[('plant_' + str(ac[1])[:2], d)] += 1
                if ac and ac[0] == 'BUILD_PASTURE': P[('build_p', d)] += 1
                if ac and ac[0] == 'BUILD_COOP': P[('build_c', d)] += 1
                if ac and ac[0] == 'PASS': P[('pass', d)] += 1
            if h == 23:
                P[('money', d)] += float(fm.get('money', 0)); P[('hands', d)] += len(fm.get('hands') or [])
                for row in fm['tiles']:
                    for tt in row:
                        if isinstance(tt, dict):
                            if tt.get('animal'): P[('an', d)] += 1
                            elif tt.get('kind') == 'PLANT': P[('cr_' + str(tt.get('crop'))[:2], d)] += 1
        for it, d in first_sale.items(): P[('fs_' + it[:3], 'sum')] += d; P[('fs_' + it[:3], 'n')] += 1
    return P, n


G, ng = prof(gold); U, nu = prof(ours)
print('开局逐日 金牌 %d 席 | 我方 %d 席 (每席均值)' % (ng, nu))


def line(label, key, fmt='%5.0f'):
    print('  %-8s ' % label + ' '.join(('d%02d ' + fmt + '|' + fmt) % (d, G[(key, d)] / max(1, ng), U[(key, d)] / max(1, nu)) for d in DAYS))


line('钱h23', 'money'); line('断流h', 'broke', '%4.1f'); line('雇工', 'hands', '%4.1f'); line('雇佣', 'hire', '%4.1f'); line('空转', 'pass', '%4.0f')
line('买牛', 'buy_CO', '%4.1f'); line('买羊', 'buy_SH', '%4.1f'); line('买鹅', 'buy_GO', '%4.1f'); line('建牧', 'build_p', '%4.1f'); line('畜格', 'an', '%4.1f')
line('瓜种', 'seed_ME', '%4.1f'); line('莓种', 'seed_ST', '%4.1f'); line('麦种', 'seed_WH', '%4.1f'); line('买麦', 'buyW', '%4.1f'); line('买地', 'land', '%4.2f')
line('种瓜', 'plant_ME', '%4.1f'); line('种莓', 'plant_ST', '%4.1f'); line('种麦', 'plant_WH', '%4.1f')
line('瓜格', 'cr_ME', '%4.1f'); line('莓格', 'cr_ST', '%4.1f'); line('麦格', 'cr_WH', '%4.1f')
fs = ['%s 金 %.1f|我 %.1f' % (it, G[('fs_' + it, 'sum')] / max(1, G[('fs_' + it, 'n')]), U[('fs_' + it, 'sum')] / max(1, U[('fs_' + it, 'n')])) for it in ('MEL', 'WHE', 'MIL', 'WOO', 'STR', 'FER', 'EGG')]
print('  首次卖出日: ' + '  '.join(fs))
