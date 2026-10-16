# 天梯读数(测量提交专用): 按提交 id 拉全部对局 → 评分轨迹 / W-L / 双方钱 / 对手分布; 下载 ≤MAXDL 局回放做同局钱核对
# API 预算: ListEpisodes 1 次/提交, 回放 ≤ MAXDL(默认 15), 间隔 ≥1.2s; 429 即停. 用法: python ladder_readout.py 55959063 [maxdl=15]
import requests, json, time, os, sys, statistics
SUB = int(sys.argv[1]) if len(sys.argv) > 1 else 55959063
MAXDL = int(sys.argv[2]) if len(sys.argv) > 2 else 15
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; os.makedirs(OUT, exist_ok=True)
REP = '/mnt/d/kaggle/data/reports'; os.makedirs(REP, exist_ok=True)
ses = requests.Session()
ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json',
                    'Authorization': 'Bearer ' + open(os.path.expanduser('~/.kaggle/access_token')).read().strip()})
r = ses.post('https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes', json={'submissionId': SUB}, timeout=30)
if r.status_code != 200:
    print('ListEpisodes HTTP', r.status_code, '— 停手'); sys.exit(1)
eps = sorted(r.json().get('episodes', []), key=lambda e: e.get('endTime', ''))
rows = []
for ep in eps:
    ags = ep.get('agents', [])
    me = next((a for a in ags if a.get('submissionId') == SUB), None)
    op = next((a for a in ags if a.get('submissionId') != SUB), None)
    if not me or not op: continue
    rows.append({'ep': int(ep['id']), 'end': ep.get('endTime', ''), 'my_reward': me.get('reward'), 'my_score': me.get('updatedScore'),
                 'opp_reward': op.get('reward'), 'opp_score': op.get('updatedScore'), 'opp_sub': op.get('submissionId'), 'opp_team': (op.get('teamName') or op.get('teamId'))})
n = len(rows); W = sum(1 for x in rows if (x['my_reward'] or 0) > (x['opp_reward'] or 0)); L = sum(1 for x in rows if (x['my_reward'] or 0) < (x['opp_reward'] or 0))
lines = ['# 天梯读数 sub %d — %s' % (SUB, time.strftime('%Y-%m-%d %H:%M %Z')), '', '- 局数 %d, W-L %d-%d' % (n, W, L)]
if rows:
    mys = [x['my_reward'] or 0 for x in rows]; ops = [x['opp_reward'] or 0 for x in rows]
    lines.append('- 我方钱 均 %.0f 中位 %.0f (min %.0f / max %.0f); 对手钱 均 %.0f 中位 %.0f' % (statistics.mean(mys), statistics.median(mys), min(mys), max(mys), statistics.mean(ops), statistics.median(ops)))
    lines.append('- 评分轨迹(按时间): ' + ' → '.join('%.0f' % (x['my_score'] or 0) for x in rows))
    # 按对手分段的胜率
    bands = [(0, 1000), (1000, 1400), (1400, 1800), (1800, 2400), (2400, 9999)]
    for lo, hi in bands:
        b = [x for x in rows if lo <= (x['opp_score'] or 0) < hi]
        if b:
            w = sum(1 for x in b if (x['my_reward'] or 0) > (x['opp_reward'] or 0))
            lines.append('- 对手 %d-%d 段: %d 局 W %d, 我方均钱 %.0f / 对手均钱 %.0f' % (lo, hi, len(b), w, statistics.mean([x['my_reward'] or 0 for x in b]), statistics.mean([x['opp_reward'] or 0 for x in b])))
    lines.append(''); lines.append('| ep | 结束 | 我钱 | 我分 | 对手钱 | 对手分 | 对手 |'); lines.append('|---|---|---|---|---|---|---|')
    for x in rows: lines.append('| %d | %s | %.0f | %.0f | %.0f | %.0f | %s |' % (x['ep'], x['end'][:16], x['my_reward'] or 0, x['my_score'] or 0, x['opp_reward'] or 0, x['opp_score'] or 0, x['opp_team']))
# 回放下载(预算内), 供 market_autopsy 口径核对
dl = 0
for x in rows[::-1]:
    if dl >= MAXDL: break
    fp = OUT + '/%d.json' % x['ep']
    if os.path.exists(fp): continue
    rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % x['ep'], timeout=120); time.sleep(2)
    if rr.status_code == 429: lines.append('- ⚠ 429 限速, 回放下载停在 %d 局' % dl); break
    if rr.status_code == 200 and len(rr.content) > 100000: open(fp, 'wb').write(rr.content); dl += 1
lines.append('- 回放已下 %d 局到 %s(本次新下 %d)' % (len([f for f in os.listdir(OUT) if f.endswith('.json')]), OUT, dl))
rep = REP + '/ladder_%d_%s.md' % (SUB, time.strftime('%m%d'))
open(rep, 'w', encoding='utf-8').write('\n'.join(lines) + '\n'); json.dump(rows, open(OUT + '/rows.json', 'w'))
print('\n'.join(lines[:12])); print('report ->', rep)
