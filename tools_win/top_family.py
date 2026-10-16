# 顶尖回放归族(0904): 每席首 100 步动作 JSON 的 sha1 前 16 位 = our_h100, 对照 census/h100_map.csv 归到家族(F1..), 未见 = NEW(按 h100 自聚类);
# 同时汇总 top_crawl 的现役分布(评分段 × 队). 用法: python top_family.py [MINDATE=2026-09-03] [MINR=2300]
import json, glob, os, sys, csv, hashlib, collections
MINDATE = sys.argv[1] if len(sys.argv) > 1 else '2026-09-03'; MINR = float(sys.argv[2]) if len(sys.argv) > 2 else 2300
MAP = '/mnt/d/kaggle/data/census/h100_map.csv'; MAN = '/mnt/d/kaggle/data/gold_pool/gold_manifest.csv'
mp = {r['our_h100']: r['family'] for r in csv.DictReader(open(MAP))} if os.path.exists(MAP) else {}
man = {(r['episode_id'], int(r['seat'])): r for r in csv.DictReader(open(MAN))}
files = {os.path.basename(f).split('.')[0]: f for f in glob.glob('/mnt/d/kaggle/data/live_gold/1*.json') + glob.glob('/mnt/d/kaggle/data/gold_pool/replays/1*.json')}
def h100(rep, seat):
    acts = [rep['steps'][t][seat].get('action') for t in range(1, min(101, len(rep['steps'])))]
    return hashlib.sha1(json.dumps(acts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
rows = []
for (ep, seat), r in man.items():
    if r['date'] < MINDATE or float(r['rating'] or 0) < MINR or ep not in files: continue
    try: rep = json.load(open(files[ep]))
    except Exception: continue
    h = h100(rep, seat); fam = mp.get(h, 'NEW'); shops = list((rep['steps'][-1][0]['observation'].get('town') or {}).get('unlocked_shops') or [])
    won = float(rep['rewards'][seat] or 0) > float(rep['rewards'][1 - seat] or 0)
    rows.append({'ep': ep, 'seat': seat, 'team': r['team'], 'rating': float(r['rating']), 'bank': float(r['bank']), 'h100': h, 'family': fam, 'won': won, 'shops': shops})
print('顶尖席位 %d(日期 >= %s, 评分 >= %.0f, 已有回放)' % (len(rows), MINDATE, MINR))
fam = collections.Counter(r['family'] for r in rows); print('家族分布:', dict(fam))
byh = collections.defaultdict(list)
for r in rows: byh[r['h100']].append(r)
print('按 h100 聚类(前 12):')
for h, g in sorted(byh.items(), key=lambda kv: -len(kv[1]))[:12]:
    teams = collections.Counter(str(x['team']) for x in g)
    print('  %s %-4s 席位 %2d 胜 %2d 均分 %.0f 均钱 %.0f 队 %s' % (h, g[0]['family'], len(g), sum(1 for x in g if x['won']), sum(x['rating'] for x in g) / len(g), sum(x['bank'] for x in g) / len(g), dict(teams.most_common(4))))
crawl = sorted(glob.glob('/mnt/d/kaggle/data/census/top_crawl_*.json'))
if crawl:
    c = json.load(open(crawl[-1])); ag = c['agents']
    bands = collections.Counter()
    for s, v in ag.items():
        sc = v['score']; bands['>=2800' if sc >= 2800 else '2600-2800' if sc >= 2600 else '2400-2600' if sc >= 2400 else '2200-2400' if sc >= 2200 else '<2200'] += 1
    print('爬取记录 %s: 现役 submission %d 个, 评分段分布 %s' % (os.path.basename(crawl[-1]), len(ag), dict(bands)))
    eps = c['episodes']; pairs = collections.Counter()
    for e in eps:
        if len(e['agents']) == 2 and (e['endTime'] or '') >= MINDATE:
            a, b = e['agents']; pairs[(round(min(a['score'], b['score']) / 200) * 200)] += 1
    print('09-03 起对局按「双方较低分」分段(200 分一档):', dict(sorted(pairs.items())))
json.dump(rows, open('/mnt/d/kaggle/data/census/top_family_%s.json' % MINDATE.replace('-', ''), 'w'), ensure_ascii=False)
