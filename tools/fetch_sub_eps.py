# -*- coding: utf-8 -*-
# 收【任一提交】的天梯对局:先负局(对手分高者先), 再按对手分从高到低的胜局;≤MAX 局;两席都抽带:
#   该提交自己的席位 → analysis/sub_<id>_tapes/(它的路线族);对面席位 → analysis/ladder_opp_tapes_high/(高段位对手池)。
# 前置:tools/ladder_readout.py <id> 0 已落 rows.json。token 读 ~/.kaggle/access_token, 不打印;429 即停。用法: python tools/fetch_sub_eps.py <sub_id> <max>
import os, sys, json, time, subprocess, requests
SUB = int(sys.argv[1]); MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 5
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; AN = '/mnt/d/kaggle/data/analysis'; PY = '/home/mio/lz/bin/python'
rows = json.load(open(OUT + '/rows.json'))
rows = [r for r in rows if (r['opp_reward'] or 0) > 0 and not os.path.exists(OUT + '/%d.json' % r['ep'])]
losses = sorted([r for r in rows if (r['my_reward'] or 0) < (r['opp_reward'] or 0)], key=lambda r: -(r['opp_score'] or 0))
wins = sorted([r for r in rows if (r['my_reward'] or 0) > (r['opp_reward'] or 0)], key=lambda r: -(r['opp_score'] or 0))
picks = (losses + wins)[:MAX]
tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Authorization': 'Bearer ' + tok})
n = 0
for r in picks:
    rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % r['ep'], timeout=120)
    if rr.status_code == 429:
        print('429 限速, 停在第 %d 局' % n); break
    if rr.status_code == 200 and len(rr.content) > 100000:
        open(OUT + '/%d.json' % r['ep'], 'wb').write(rr.content); n += 1
        env = dict(os.environ, OUTD=AN + '/ladder_opp_tapes_high', ME_OUTD=AN + '/sub_%d_tapes' % SUB)
        out = subprocess.run([PY, 'intent/ep_autopsy.py', OUT + '/%d.json' % r['ep'], str(r['my_reward'])], capture_output=True, text=True, cwd='/mnt/d/kaggle/kaggriculture', env=env).stdout
        first = [l for l in out.splitlines() if l.startswith('ep ')]
        print('%s | %s | opp_rating %.0f' % ('L' if r['my_reward'] < r['opp_reward'] else 'W', first[0][:120] if first else '?', r['opp_score'] or 0))
    time.sleep(2)
print('本次新下 %d 局(候选 %d, 上限 %d)' % (n, len(picks), MAX))
