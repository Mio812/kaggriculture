# -*- coding: utf-8 -*-
# 每日强者筛选(0916, USER「每日数据筛选强者现在也没有真正的去做」):从官方日包窗口里, 按【血统族 × 经济 × 新近度】把强者筛出来, 而不只是建池。
#   每局抽两席的特征(缓存到 index/ep_features/<ep>.json, 增量):队名 / 终局钱 / 对局时分 / d0-d5 卖单签名(血统族) / d6-d9 卖单签名 / 畜群 / 买地日 / 麦交易件数 / 番茄件数。
#   报表:①族普查(窗口内前 300 名的队按族计数 + 族间交手胜率, 谁在打赢 V4x 族)②按「对强者的均钱」排队, 带族标签与当前排名 ③最近 2 天首次出现的高钱队(藏牌入场)。
#   用法: [WIN_DAYS=6] [NPROC=8] python intent/strong_screen.py   (日包与榜面快照由 tools/daily_top.py 拉)
import os, sys, json, csv, glob, collections, datetime, time
from multiprocessing import Pool
DAILY = '/mnt/d/kaggle/data/daily'; IDX = '/mnt/d/kaggle/data/index'; FEAT = IDX + '/ep_features'
WIN_DAYS = int(os.environ.get('WIN_DAYS', '6')); NPROC = int(os.environ.get('NPROC', '8'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ME = ('MioValentine',)
V4X_SIG = 'WH73|FE3|FE5 WH2|FE4 WH5|FE7 WH2|FE5 WH2'          # yhay81/ahmed V4x 血统的 d0-d5 卖单签名(0916 六局负局 + V43 本尊重打核对)


def sig_days(acts, d0, d1):
    out = []
    for d in range(d0, d1 + 1):
        c = collections.Counter()
        for t in range(d * 24, d * 24 + 24):
            if t >= len(acts): break
            for m in (acts[t].get('market') or []):
                if m and m[0] == 'SELL' and len(m) > 2: c[m[1][:2]] += int(m[2])
        out.append(' '.join('%s%d' % (k, v) for k, v in sorted(c.items())))
    return '|'.join(out)


def feat_one(path):
    ep = os.path.basename(path)[:-5]; cache = FEAT + '/%s.json' % ep
    if os.path.exists(cache):
        try: return json.load(open(cache))
        except Exception: pass
    try:
        J = json.load(open(path))
    except Exception:
        return None
    ST = J['steps']; names = (J.get('info') or {}).get('TeamNames') or ['?', '?']; rew = J.get('rewards') or [None, None]
    day0 = None
    r = {'ep': ep, 'seed': (J.get('info') or {}).get('seed'), 'seats': []}
    for s in (0, 1):
        acts = [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
        herd = collections.Counter(); land = []; churn = 0; tomato_sold = 0; hires = 0
        for t, a in enumerate(acts):
            for m in (a.get('market') or []):
                if not m: continue
                if m[0] == 'BUY_ANIMAL': herd[m[1]] += int(m[2])
                elif m[0] == 'BUY_LAND': land.append(t // 24)
                elif m[0] == 'HIRE': hires += 1
                elif m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT' and int(m[2]) >= 20: churn += int(m[2])
                elif m[0] == 'SELL' and len(m) > 2 and m[1] == 'TOMATO': tomato_sold += int(m[2])
        r['seats'].append({'team': names[s], 'money': rew[s], 'sig05': sig_days(acts, 0, 5), 'sig69': sig_days(acts, 6, 9), 'herd': dict(herd), 'land': land, 'hires': hires, 'churn': churn, 'tomato': tomato_sold})
    try:
        os.makedirs(FEAT, exist_ok=True); json.dump(r, open(cache, 'w'))
    except Exception: pass
    return r


if __name__ == '__main__':
    t0 = time.time(); today = datetime.date.today()
    mans = {}
    for f in sorted(glob.glob(DAILY + '/manifests/m_*.csv')):
        day = os.path.basename(f)[2:12]
        if (today - datetime.date.fromisoformat(day)).days >= WIN_DAYS: continue
        for row in csv.DictReader(open(f, encoding='utf-8')): mans[row['episode_id']] = dict(row, day=day)
    paths = [DAILY + '/%s.json' % e for e in mans if os.path.exists(DAILY + '/%s.json' % e)]
    print('日包窗口 %d 天, 清单 %d 局, 在盘 %d 局' % (WIN_DAYS, len(mans), len(paths)))
    with Pool(NPROC) as P: feats = [x for x in P.map(feat_one, paths, chunksize=4) if x]
    lb = json.load(open(IDX + '/leaderboard_latest.json')) if os.path.exists(IDX + '/leaderboard_latest.json') else {'snapshot': '?', 'teams': []}
    rank = {t['team']: t for t in lb['teams']}
    fam_of = {}
    sigcount = collections.Counter(s['sig05'] for r in feats for s in r['seats'])
    fam_names = {}
    for i, (sg, n) in enumerate(sigcount.most_common()):
        fam_names[sg] = 'V4x' if sg == V4X_SIG else ('F%d' % (i + 1))
    T = collections.defaultdict(lambda: {'g': 0, 'w': 0, 'money': 0.0, 'opp_money': 0.0, 'days': set(), 'fam': collections.Counter(), 'churn': 0, 'tomato': 0, 'best': 0.0})
    cross = collections.defaultdict(lambda: [0, 0])
    for r in feats:
        m = mans.get(r['ep'], {}); day = m.get('day', '?')
        a, b = r['seats']
        for s, o in ((a, b), (b, a)):
            if s['money'] is None or o['money'] is None: continue
            t = T[s['team']]; t['g'] += 1; t['w'] += 1 if s['money'] > o['money'] else 0; t['money'] += s['money']; t['opp_money'] += o['money']; t['days'].add(day)
            t['fam'][fam_names[s['sig05']]] += 1; t['churn'] += 1 if s['churn'] >= 200 else 0; t['tomato'] += 1 if s['tomato'] >= 20 else 0; t['best'] = max(t['best'], s['money'])
        fa, fb = fam_names[a['sig05']], fam_names[b['sig05']]
        if fa != fb and a['money'] is not None and b['money'] is not None:
            cross[(fa, fb)][0] += 1 if a['money'] > b['money'] else 0; cross[(fa, fb)][1] += 1
            cross[(fb, fa)][0] += 1 if b['money'] > a['money'] else 0; cross[(fb, fa)][1] += 1
    print('榜面快照 %s;窗口内队 %d;族(按 d0-d5 卖单签名):' % (lb.get('snapshot'), len(T)))
    for sg, n in sigcount.most_common(8):
        teams = set(s['team'] for r in feats for s in r['seats'] if s['sig05'] == sg)
        top300 = sum(1 for tm in teams if rank.get(tm, {}).get('rank', 9999) <= 300)
        print('  %-4s 席位 %4d 队 %3d(前 300 名 %3d): %s' % (fam_names[sg], n, len(teams), top300, sg[:70]))
    fams = [fam_names[sg] for sg, _ in sigcount.most_common(6)]
    print('族间交手胜率(行胜列, 只算异族局):')
    for fa in fams:
        row = []
        for fb in fams:
            if fa == fb: row.append('   -   '); continue
            w, n = cross.get((fa, fb), [0, 0]); row.append('%3d/%-3d' % (w, n) if n else '   .   ')
        print('  %-4s %s' % (fa, ' '.join(row)))
    rows = []
    for tm, t in T.items():
        rk = rank.get(tm, {}); fam = t['fam'].most_common(1)[0][0]
        rows.append((t['money'] / t['g'], tm, t['g'], t['w'], t['opp_money'] / t['g'], fam, rk.get('rank'), rk.get('score'), sorted(t['days']), t['churn'], t['tomato'], t['best']))
    rows.sort(key=lambda x: -x[0])
    print('按窗口内均钱排的前 40 队(全部是日包=高分局语境):')
    print('   均钱    队名                 局  胜  对手均钱 族   当前名次/分     在盘天数  麦交易局 番茄局 最高局')
    for r in rows[:40]:
        print('  %6.0f  %-20s %3d %3d  %6.0f  %-4s %5s/%-7s  %d(%s-%s) %3d %3d %6.0f' % (r[0], r[1][:20], r[2], r[3], r[4], r[5], r[6], ('%.0f' % r[7]) if r[7] else '?', len(r[8]), r[8][0][5:] if r[8] else '', r[8][-1][5:] if r[8] else '', r[9], r[10], r[11]))
    recent = sorted(set(m['day'] for m in mans.values()))[-2:]
    new = [r for r in rows if r[8] and r[8][0] in recent and r[2] >= 3]
    print('最近 2 天(%s)首次出现且 ≥3 局的队(藏牌入场候选), 按均钱:' % ','.join(recent))
    for r in sorted(new, key=lambda x: -x[0])[:15]:
        print('  %6.0f  %-20s %3d 局 胜 %3d 族 %-4s 当前 %s/%s' % (r[0], r[1][:20], r[2], r[3], r[5], r[6], ('%.0f' % r[7]) if r[7] else '?'))
    mine = [r for r in rows if r[1] in ME]
    for r in mine: print('我方在日包里: %s %d 局 胜 %d 均钱 %.0f 族 %s' % (r[1], r[2], r[3], r[0], r[5]))
    json.dump({'snapshot': lb.get('snapshot'), 'families': {fam_names[sg]: sg for sg, _ in sigcount.most_common(12)}, 'teams': [{'team': r[1], 'money': r[0], 'games': r[2], 'wins': r[3], 'opp_money': r[4], 'fam': r[5], 'rank': r[6], 'score': r[7], 'days': r[8], 'churn_games': r[9], 'tomato_games': r[10], 'best': r[11]} for r in rows], 'cross': {'%s>%s' % k: v for k, v in cross.items()}}, open(IDX + '/strong_screen_%s.json' % today.isoformat(), 'w'), ensure_ascii=False)
    print('[%.0fs] 写 %s' % (time.time() - t0, IDX + '/strong_screen_%s.json' % today.isoformat()))
