# 金池数据筛选: 对本地全部金池/实时金区回放过全套闸, 产出 gold_filtered.csv + 商店前缀覆盖表
# 闸: G1 日期>=2026-08-28 · G2 双方评分>=1600 · G3 本席评分>=RMIN · G4 对手 bank>=30k · G5 本席 bank<=200k · G6 双方 DONE
#     G7 非平局(|r0-r1|>=1) · G8 引擎指纹 = 现行(version/module_version/marketParams 与当前天梯回放一致)
import csv, json, glob, os, sys, collections, hashlib
RMIN = float(sys.argv[1]) if len(sys.argv) > 1 else 2200
MINDATE = sys.argv[2] if len(sys.argv) > 2 else '2026-08-28'
OUT = '/mnt/d/kaggle/data/gold_pool/gold_filtered.csv'
rows = list(csv.DictReader(open('/mnt/d/kaggle/data/gold_pool/gold_manifest.csv')))
pair = {(r['episode_id'], int(r['seat'])): r for r in rows}
files = {}
for f in glob.glob('/mnt/d/kaggle/data/gold_pool/replays/*.json') + glob.glob('/mnt/d/kaggle/data/live_gold/*.json'):
    files[os.path.basename(f).split('.')[0]] = f


def fingerprint(rep):
    cfg = rep.get('configuration') or {}
    mp = json.dumps(cfg.get('marketParams'), sort_keys=True)
    keys = ('farmHandCostMult', 'shedCapacity', 'startingMoney', 'townShopUnlockInterval', 'weedSpawnChance', 'episodeSteps')
    core = json.dumps({k: cfg.get(k) for k in keys}, sort_keys=True)
    return (str(rep.get('version')), str(rep.get('module_version')), hashlib.md5((mp + core).encode()).hexdigest()[:8])


ref_file = sorted(glob.glob('/mnt/d/kaggle/data/ladder_55977538/1*.json'))[0]
REF = fingerprint(json.load(open(ref_file)))
print('现行引擎指纹(取自天梯回放 %s): %s' % (os.path.basename(ref_file), REF))
funnel = collections.Counter(); out = []; fp_seen = collections.Counter()
eps = sorted({r['episode_id'] for r in rows if r['episode_id'] in files})
for i, ep in enumerate(eps):
    try:
        rep = json.load(open(files[ep]))
    except Exception:
        funnel['unreadable'] += 1
        continue
    fp = fingerprint(rep); fp_seen[fp] += 1
    statuses = [str(s.get('status')) for s in rep['steps'][-1]]
    rewards = [float(s.get('reward') or 0) for s in rep['steps'][-1]]
    last = rep['steps'][-1][0]['observation']
    shops = list((last.get('town') or {}).get('unlocked_shops') or [])
    for seat in (0, 1):
        r = pair.get((ep, seat)); o = pair.get((ep, 1 - seat))
        if r is None or o is None:
            funnel['no_manifest_pair'] += 1
            continue
        funnel['seats'] += 1
        g = {}
        g['G1_date'] = r['date'] >= MINDATE
        g['G2_both1600'] = float(r['rating'] or 0) >= 1600 and float(o['rating'] or 0) >= 1600
        g['G3_seat_rmin'] = float(r['rating'] or 0) >= RMIN
        g['G4_opp_bank'] = float(o['bank'] or 0) >= 30000
        g['G5_own_bank'] = float(r['bank'] or 0) <= 200000
        g['G6_done'] = statuses == ['DONE', 'DONE']
        g['G7_notie'] = abs(rewards[0] - rewards[1]) >= 1
        g['G8_engine'] = fp == REF
        for k, v in g.items():
            if not v:
                funnel['fail_' + k] += 1
        if all(g.values()):
            funnel['pass'] += 1
            money = last['farms'][seat]['money']; omoney = last['farms'][1 - seat]['money']
            out.append({'episode_id': ep, 'date': r['date'], 'seat': seat, 'team': r['team'], 'rating': r['rating'], 'opp_team': o['team'], 'opp_rating': o['rating'],
                        'bank': money, 'opp_bank': omoney, 'won': int(money > omoney), 'shop1': shops[0] if len(shops) > 0 else '', 'shop2': shops[1] if len(shops) > 1 else '',
                        'shop3': shops[2] if len(shops) > 2 else '', 'n_shops': len(shops), 'file': files[ep]})
    if (i + 1) % 100 == 0:
        print('  已扫 %d/%d' % (i + 1, len(eps)), flush=True)
out.sort(key=lambda r: (r['date'], -float(r['rating'] or 0)), reverse=True)
with open(OUT, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print('漏斗:', dict(funnel))
print('引擎指纹分布:', {str(k): v for k, v in fp_seen.most_common(4)})
print('通过 %d 席 → %s' % (len(out), OUT))
teams = collections.Counter(r['team'] for r in out)
print('队数 %d; ≥5 席的队 %d; 前 8 队:' % (len(teams), sum(1 for t, c in teams.items() if c >= 5)), teams.most_common(8))
pre = collections.Counter((r['shop1'], r['shop2']) for r in out)
print('商店前缀(前两家)覆盖, 前 12:')
for k, v in pre.most_common(12):
    print('   %-16s %-16s %3d 席 (赢 %d)' % (k[0], k[1], v, sum(1 for r in out if (r['shop1'], r['shop2']) == k and r['won'])))
pre1 = collections.Counter(r['shop1'] for r in out)
print('第一家商店覆盖:', dict(pre1.most_common()))
byday = collections.Counter(r['date'] for r in out)
print('按日:', dict(sorted(byday.items())))
