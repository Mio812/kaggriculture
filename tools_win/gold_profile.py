# 金牌区运营画像: 从 gold_manifest 选稳定顶级队(>=MINSEATS 席, 均分 >=MEANR), 对本地有回放的局按席位算 6 天段画像; 同时给出「我方(q 4 局 + o 10 局)」对照
import csv, json, glob, os, collections, statistics as st, sys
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
MINR = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
MINDATE = sys.argv[5] if len(sys.argv) > 5 else '2026-08-28'
pair = {}
for r in rows:
    pair[(r['episode_id'], int(r['seat']))] = r
def gate(r):
    o = pair.get((r['episode_id'], 1 - int(r['seat'])))
    if o is None:
        return False
    return float(r['rating'] or 0) >= MINR and float(o['rating'] or 0) >= 1600 and float(o['bank'] or 0) >= 30000 and float(r['bank'] or 0) <= 200000 and r['date'] >= MINDATE
sel = [(r['episode_id'], int(r['seat']), r['team'], float(r['rating'] or 0)) for r in rows if r['team'] in top_teams and r['episode_id'] in files and gate(r)]
print('闸: 席位评分>=%.0f, 对手评分>=1600, 对手 bank>=30k, 本席 bank<=200k, 日期>=%s ⇒ 席位 %d' % (MINR, MINDATE, len(sel)))
sel = sel[:MAXEP]
print('稳定顶级队 %d, 有回放席位 %d(取 %d)' % (len(top_teams), sum(1 for r in rows if r['team'] in top_teams and r['episode_id'] in files), len(sel)))
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
BKS = ('d00', 'd06', 'd12', 'd18', 'd24')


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
            P[bk + '_uh'] += 1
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
            if not mo or len(mo) < 2:
                continue
            q = 0
            if len(mo) >= 3:
                try:
                    q = int(mo[2])
                except Exception:
                    q = 0
            if mo[0] == 'BUY_ANIMAL':
                P['buy_' + str(mo[1])[:2]] += q
            elif mo[0] == 'BUY_LAND':
                P['land_d%02d' % d] += 1
        if h == 12:
            P[bk + '_hands'] += len(f.get('hands') or [])
            P[bk + '_days'] += 1
            P[bk + '_quad'] += len(f.get('unlocked_quadrants') or [])
            an = []
            for y, row in enumerate(tiles):
                for x, tt in enumerate(row):
                    if isinstance(tt, dict):
                        if tt.get('animal'):
                            P[bk + '_an_' + tt['animal'][:2]] += 1
                            an.append((x, y))
                        elif tt.get('kind') == 'PLANT':
                            P[bk + '_cr_' + str(tt.get('crop'))[:2]] += 1
                        elif tt.get('kind') == 'WEED':
                            P[bk + '_weed'] += 1
                    elif tt is None:
                        P[bk + '_empty'] += 1
            if len(an) >= 2:
                P[bk + '_an_spread'] += st.mean(abs(a[0] - b[0]) + abs(a[1] - b[1]) for i, a in enumerate(an) for b in an[i + 1:])
                P[bk + '_an_spread_n'] += 1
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


def agg(items):
    P = collections.Counter()
    n = 0
    for ep, seat in items:
        try:
            rep = json.load(open(files[ep] if ep in files else ep))
        except Exception:
            continue
        profile(rep['steps'], seat, P)
        n += 1
    return P, n


G, ng = agg([(ep, seat) for ep, seat, team, rt in sel])
ours = []
for sub in ('55977538', '55974501'):
    for f in glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % sub):
        rep = json.load(open(f))
        names = rep['info'].get('TeamNames') or []
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0)
        ours.append((f, me))
U, nu = agg(ours)
print('画像: 金牌区 %d 席 vs 我方 %d 席(q4+o10)  [每席均值, 金|我]' % (ng, nu))


def row(label, fn, fmt='%6.1f'):
    cells = []
    for bk in BKS:
        cells.append(('%s ' + fmt + '|' + fmt) % (bk, fn(G, ng, bk), fn(U, nu, bk)))
    print('  %-12s ' % label + '  '.join(cells))


row('雇工(h12)', lambda P, n, bk: P[bk + '_hands'] / max(1, P[bk + '_days']))
row('象限', lambda P, n, bk: P[bk + '_quad'] / max(1, P[bk + '_days']), '%4.2f')
for sp, lab in (('CO', '牛(格)'), ('SH', '羊(格)'), ('GO', '鹅(格)')):
    row(lab, lambda P, n, bk, sp=sp: P[bk + '_an_' + sp] / max(1, P[bk + '_days']))
row('畜群离散', lambda P, n, bk: P[bk + '_an_spread'] / max(1, P[bk + '_an_spread_n']), '%5.2f')
for cr, lab in (('ST', '莓(格)'), ('WH', '麦(格)'), ('ME', '瓜(格)'), ('CA', '萝(格)'), ('TO', '番(格)')):
    row(lab, lambda P, n, bk, cr=cr: P[bk + '_cr_' + cr] / max(1, P[bk + '_days']))
row('空格', lambda P, n, bk: P[bk + '_empty'] / max(1, P[bk + '_days']))
row('杂草', lambda P, n, bk: P[bk + '_weed'] / max(1, P[bk + '_days']))
for cr, lab in (('ST', '种莓/段'), ('WH', '种麦/段'), ('ME', '种瓜/段'), ('CA', '种萝/段'), ('TO', '种番/段')):
    row(lab, lambda P, n, bk, cr=cr: P[bk + '_plant_' + cr] / n)
row('走步/工作', lambda P, n, bk: P[bk + '_move'] / max(1, P[bk + '_work']), '%4.2f')
row('空转/段', lambda P, n, bk: P[bk + '_pass'] / n, '%5.0f')
row('钱增/段', lambda P, n, bk: P[bk + '_dm'] / n, '%6.0f')
print('  买畜/席: 牛 %.1f|%.1f 羊 %.1f|%.1f 鹅 %.1f|%.1f | DIG/席 %.1f|%.1f | 莓产出夜 浇+肥覆盖 %.0f%%|%.0f%% | 未喂 %.1f%%|%.1f%% 未照料 %.1f%%|%.1f%%' % (
    G['buy_CO'] / ng, U['buy_CO'] / nu, G['buy_SH'] / ng, U['buy_SH'] / nu, G['buy_GO'] / ng, U['buy_GO'] / nu, G['dig'] / ng, U['dig'] / nu,
    100 * G['bpf'] / max(1, G['bp']), 100 * U['bpf'] / max(1, U['bp']), 100 * G['unfed'] / max(1, G['ad']), 100 * U['unfed'] / max(1, U['ad']),
    100 * G['uncared'] / max(1, G['ad']), 100 * U['uncared'] / max(1, U['ad'])))
ld = sorted((k, G[k] / ng) for k in G if k.startswith('land_d'))
print('  金牌买地日分布: ' + ' '.join('%s %.2f' % (k[-3:], v) for k, v in ld))
