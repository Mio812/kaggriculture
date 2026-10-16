# 顶尖回放链式拉取(0904, USER:「天梯只用顶尖的数据去分析」): 从一个已知 submission 出发, 每次 ListEpisodes 取对局里评分最高的未见 submission 继续爬,
# 直到触到榜顶; 沿途所有对局记录(双方 sub/team/updatedScore/reward/endTime)落盘; 只下载「双方评分 >= MIN_SCORE 且 endTime >= DATE」的回放.
# 预算: ListEpisodes <= MAX_CALLS, 回放 <= MAXDL, 间隔 >= 1.5s, 429 即停. 用法: python top_pull.py START_SUB [DATE=2026-09-03] [MAX_CALLS=6] [MAXDL=20] [MIN_SCORE=2300]
import requests, json, csv, os, sys, time
START = int(sys.argv[1]); DATE = sys.argv[2] if len(sys.argv) > 2 else '2026-09-03'
MAX_CALLS = int(sys.argv[3]) if len(sys.argv) > 3 else 6; MAXDL = int(sys.argv[4]) if len(sys.argv) > 4 else 20; MIN_SCORE = float(sys.argv[5]) if len(sys.argv) > 5 else 2300
OUT = '/mnt/d/kaggle/data/live_gold'; CENSUS = '/mnt/d/kaggle/data/census'; MAN = '/mnt/d/kaggle/data/gold_pool/gold_manifest.csv'
os.makedirs(OUT, exist_ok=True); os.makedirs(CENSUS, exist_ok=True)
MY_SUBS = {55977538, 55982748, 55974501, 55973463, 55972939, 55963377}
ses = requests.Session()
ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + open(os.path.expanduser('~/.kaggle/access_token')).read().strip()})
seen_subs = set(); episodes = {}; agents_seen = {}; calls = 0; cur = START; log = []
while calls < MAX_CALLS and cur is not None:
    r = ses.post('https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes', json={'submissionId': cur}, timeout=30); calls += 1; time.sleep(1.5)
    if r.status_code == 429: print('429 — 停'); break
    if r.status_code != 200: print('HTTP', r.status_code, 'sub', cur); break
    seen_subs.add(cur); eps = r.json().get('episodes', []); best = None
    for ep in eps:
        ags = []
        for a in ep.get('agents', []):
            sub = a.get('submissionId'); sc = float(a.get('updatedScore') or 0); tm = a.get('teamId')
            ags.append({'sub': sub, 'team': tm, 'score': sc, 'reward': float(a.get('reward') or 0), 'seat': a.get('index')})
            if sub and sub not in MY_SUBS:
                prev = agents_seen.get(sub)
                if prev is None or sc > prev['score']: agents_seen[sub] = {'team': tm, 'score': sc, 'last_end': ep.get('endTime')}
                if sub not in seen_subs and (best is None or sc > best[0]): best = (sc, sub)
        episodes[int(ep['id'])] = {'id': int(ep['id']), 'endTime': ep.get('endTime'), 'agents': ags}
    top_sc = max((a['score'] for e in eps for a in [ {'score': float(x.get('updatedScore') or 0)} for x in e.get('agents', []) ]), default=0)
    log.append('call %d sub %s: %d 局, 本页最高分 %.0f, 下一跳 %s' % (calls, cur, len(eps), top_sc, best)); print(log[-1])
    if top_sc >= 2800 and best and best[0] >= 2600: pass
    cur = best[1] if best else None
    if top_sc >= 2900: break
json.dump({'date': DATE, 'calls': calls, 'episodes': list(episodes.values()), 'agents': {str(k): v for k, v in agents_seen.items()}}, open(CENSUS + '/top_crawl_%s.json' % DATE.replace('-', ''), 'w'))
top = sorted(agents_seen.items(), key=lambda kv: -kv[1]['score'])[:20]
print('见到的现役 submission %d 个; 最高 20:' % len(agents_seen)); [print('  sub %s team %s score %.0f last %s' % (s, v['team'], v['score'], (v['last_end'] or '')[:16])) for s, v in top]
cands = [e for e in episodes.values() if (e['endTime'] or '') >= DATE and len(e['agents']) == 2 and all(a['score'] >= MIN_SCORE for a in e['agents']) and all(a['sub'] not in MY_SUBS for a in e['agents'])]
cands.sort(key=lambda e: (-min(a['score'] for a in e['agents']), e['endTime']), reverse=False)
cands.sort(key=lambda e: -min(a['score'] for a in e['agents']))
print('候选顶尖对局(双方 >= %.0f, endTime >= %s): %d' % (MIN_SCORE, DATE, len(cands)))
dl = 0; new_rows = []
for e in cands:
    if dl >= MAXDL: break
    fp = OUT + '/%d.json' % e['id']
    if not os.path.exists(fp):
        rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % e['id'], timeout=120); time.sleep(1.5)
        if rr.status_code == 429: print('429 — 停'); break
        if rr.status_code != 200 or len(rr.content) < 100000: print('回放失败', e['id'], rr.status_code, len(rr.content)); continue
        open(fp, 'wb').write(rr.content); dl += 1
    # B 块: 边车元数据 —— 与回放同时落盘, 保证事后可按【对局时刻评分】分层
    json.dump({'episode_id': e['id'], 'endTime': e.get('endTime'),
               'agents': [{'seat': a['seat'], 'submissionId': a['sub'], 'teamId': a['team'],
                           'updatedScore': a['score'], 'reward': a['reward']} for a in e['agents']],
               'pulled_from': 'top_pull', 'pulled_at': time.strftime('%Y-%m-%dT%H:%M:%S')},
              open(OUT + '/%d.meta.json' % e['id'], 'w'), indent=1)
    for a in e['agents']:
        new_rows.append({'episode_id': e['id'], 'date': (e['endTime'] or '')[:10], 'seat': (a['seat'] if a['seat'] is not None else e['agents'].index(a)), 'team': a['team'], 'rating': int(a['score']), 'bank': int(a['reward']), 'tape_cand': 0, 'replay': 1})
if new_rows:
    have = set()
    if os.path.exists(MAN):
        for r in csv.DictReader(open(MAN)): have.add((r['episode_id'], r['seat']))
    with open(MAN, 'a', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['episode_id', 'date', 'seat', 'team', 'rating', 'bank', 'tape_cand', 'replay'])
        for r in new_rows:
            if (str(r['episode_id']), str(r['seat'])) not in have: w.writerow(r)
print('ListEpisodes 用 %d 次; 新下载回放 %d 局; 清单新增 %d 行; 爬取记录 -> %s' % (calls, dl, len(new_rows), CENSUS + '/top_crawl_%s.json' % DATE.replace('-', '')))
