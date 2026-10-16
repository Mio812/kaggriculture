# 金牌区 顶级互打 赢席 vs 输席 画像(同一批稳定顶级队席位, 按终局钱分赢输), 找区分赢家的项
import csv, json, glob, os, collections, statistics as st, sys, importlib.util
spec = importlib.util.spec_from_file_location('gp', '/mnt/d/kaggle/kaggriculture/tools_win/gold_profile_lib.py')
MINSEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 5
MEANR = float(sys.argv[2]) if len(sys.argv) > 2 else 2200
MAXEP = int(sys.argv[3]) if len(sys.argv) > 3 else 120
rows = list(csv.DictReader(open('/mnt/d/kaggle/data/gold_pool/gold_manifest.csv')))
byteam = collections.defaultdict(list)
for r in rows:
    byteam[r['team']].append(float(r['rating'] or 0))
top_teams = {t for t, v in byteam.items() if len(v) >= MINSEATS and st.mean(v) >= MEANR}
files = {}
for f in glob.glob('/mnt/d/kaggle/data/gold_pool/**/*.json', recursive=True) + glob.glob('/mnt/d/kaggle/data/live_gold/**/*.json', recursive=True):
    files[os.path.basename(f).split('.')[0]] = f
sel = [(r['episode_id'], int(r['seat'])) for r in rows if r['team'] in top_teams and r['episode_id'] in files][:MAXEP]
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
BKS = ('d00', 'd06', 'd12', 'd18', 'd24')
exec(open('/mnt/d/kaggle/kaggriculture/tools_win/gold_profile.py', encoding='utf-8').read().split('def profile')[1].join(['def profile', '']).split('def agg')[0]) if False else None


def profile(steps, seat, P):
    for t in range(len(steps) - 1):
        d, h = divmod(t, 24)
        bk = 'd%02d' % (d // 6 * 6)
        f = steps[t][0]['observation']['farms'][seat]
        A = steps[t + 1][seat].get('action') or {}
        tiles = f['tiles']
        for ac in [A.get('farmer')] + list(A.get('hands') or []):
            if not ac:
                continue
            k = ac[0]
            if k in MOVES:
                P[bk + '_move'] += 1
            elif k == 'PASS':
                P[bk + '_pass'] += 1
            else:
                P[bk + '_work'] += 1
                if k == 'PLANT':
                    P[bk + '_plant_' + str(ac[1])[:2]] += 1
                if k == 'DIG':
                    P['dig'] += 1
        for mo in (A.get('market') or []):
            if not mo or len(mo) < 3:
                continue
            try:
                q = int(mo[2])
            except Exception:
                q = 0
            if mo[0] == 'BUY_ANIMAL':
                P['buy_' + str(mo[1])[:2]] += q
            if mo[0] == 'SELL':
                P[bk + '_sell_' + str(mo[1])[:2]] += min(q, 60)
        if h == 12:
            P[bk + '_hands'] += len(f.get('hands') or [])
            P[bk + '_days'] += 1
            for y, row in enumerate(tiles):
                for x, tt in enumerate(row):
                    if isinstance(tt, dict):
                        if tt.get('animal'):
                            P[bk + '_an_' + tt['animal'][:2]] += 1
                        elif tt.get('kind') == 'PLANT':
                            P[bk + '_cr_' + str(tt.get('crop'))[:2]] += 1
                        elif tt.get('kind') == 'WEED':
                            P[bk + '_weed'] += 1
                    elif tt is None:
                        P[bk + '_empty'] += 1
        if h == 22:
            for row in tiles:
                for tt in row:
                    if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY' and (d - tt.get('planted_day', d)) in (9, 11, 13, 15):
                        P['bp'] += 1
                        P['bpf'] += int(tt.get('fertilized_until_day', -1) >= d and tt.get('watered_today', False))
                    if isinstance(tt, dict) and tt.get('animal'):
                        P['ad'] += 1
                        P['unfed'] += int(not tt.get('fed_today'))
                        P['uncared'] += int(not tt.get('cared_today'))
        m0 = f['money']
        m1 = steps[t + 1][0]['observation']['farms'][seat]['money']
        P[bk + '_dm'] += m1 - m0


W = collections.Counter(); L = collections.Counter(); nw = nl = 0
for ep, seat in sel:
    try:
        rep = json.load(open(files[ep]))
    except Exception:
        continue
    steps = rep['steps']
    last = steps[-1][0]['observation']['farms']
    won = last[seat]['money'] > last[1 - seat]['money']
    if won:
        profile(steps, seat, W); nw += 1
    else:
        profile(steps, seat, L); nl += 1
print('金牌席位 赢 %d | 输 %d  [每席均值 赢|输]' % (nw, nl))


def row(label, fn, fmt='%6.1f'):
    print('  %-12s ' % label + '  '.join(('%s ' + fmt + '|' + fmt) % (bk, fn(W, nw, bk), fn(L, nl, bk)) for bk in BKS))


row('雇工', lambda P, n, bk: P[bk + '_hands'] / max(1, P[bk + '_days']))
for sp, lab in (('CO', '牛'), ('SH', '羊')):
    row(lab, lambda P, n, bk, sp=sp: P[bk + '_an_' + sp] / max(1, P[bk + '_days']))
for cr, lab in (('ST', '莓'), ('WH', '麦'), ('ME', '瓜'), ('CA', '萝')):
    row(lab, lambda P, n, bk, cr=cr: P[bk + '_cr_' + cr] / max(1, P[bk + '_days']))
row('空格', lambda P, n, bk: P[bk + '_empty'] / max(1, P[bk + '_days']))
row('杂草', lambda P, n, bk: P[bk + '_weed'] / max(1, P[bk + '_days']))
row('走步/工作', lambda P, n, bk: P[bk + '_move'] / max(1, P[bk + '_work']), '%4.2f')
row('空转', lambda P, n, bk: P[bk + '_pass'] / n, '%5.0f')
row('钱增', lambda P, n, bk: P[bk + '_dm'] / n, '%6.0f')
for it, lab in (('ST', '卖莓'), ('WH', '卖麦'), ('MI', '卖奶'), ('WO', '卖毛'), ('ME', '卖瓜')):
    row(lab, lambda P, n, bk, it=it: P[bk + '_sell_' + it] / n, '%5.0f')
print('  买牛 %.1f|%.1f 买羊 %.1f|%.1f | DIG %.1f|%.1f | 莓覆盖 %.0f%%|%.0f%% | 未喂 %.1f%%|%.1f%% 未照料 %.1f%%|%.1f%%' % (
    W['buy_CO'] / max(1, nw), L['buy_CO'] / max(1, nl), W['buy_SH'] / max(1, nw), L['buy_SH'] / max(1, nl), W['dig'] / max(1, nw), L['dig'] / max(1, nl),
    100 * W['bpf'] / max(1, W['bp']), 100 * L['bpf'] / max(1, L['bp']), 100 * W['unfed'] / max(1, W['ad']), 100 * L['unfed'] / max(1, L['ad']),
    100 * W['uncared'] / max(1, W['ad']), 100 * L['uncared'] / max(1, L['ad'])))
