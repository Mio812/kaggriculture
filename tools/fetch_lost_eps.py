# -*- coding: utf-8 -*-
# 只拉【负局】回放(按对手分降序, ≤MAX 局/次), 然后 ep_autopsy 抽对手带入活对手池。token 读 ~/.kaggle/access_token, 绝不打印;429 即停。
#   用法: python tools/fetch_lost_eps.py <sub_id> [max=10]
import os, sys, json, time, subprocess, requests
SUB = int(sys.argv[1]); MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 10
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; PY = '/home/mio/lz/bin/python'
rows = json.load(open(OUT + '/rows.json'))
lost = sorted([r for r in rows if (r['my_reward'] or 0) < (r['opp_reward'] or 0) and (r['opp_reward'] or 0) > 0], key=lambda r: -(r['opp_score'] or 0))
pend = [r for r in lost if not os.path.exists(OUT + '/%d.json' % r['ep'])]
big = sorted(pend, key=lambda r: (r['my_reward'] or 0) - (r['opp_reward'] or 0))[:2]      # 0927: 先拿差额最大的 2 局负局(大败 = 被新强模型压制的信号), 其余按对手分降序
picks = (big + [r for r in pend if r not in big])[:MAX]
tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Authorization': 'Bearer ' + tok})
n = 0; fam = []
for r in picks:
    rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % r['ep'], timeout=120)
    if rr.status_code == 429:
        print('⚠ 429 限速, 停在第 %d 局' % n); break
    if rr.status_code == 200 and len(rr.content) > 100000:
        open(OUT + '/%d.json' % r['ep'], 'wb').write(rr.content); n += 1
        out = subprocess.run([PY, 'intent/ep_autopsy.py', OUT + '/%d.json' % r['ep'], str(r['my_reward'])], capture_output=True, text=True, cwd='/mnt/d/kaggle/kaggriculture').stdout
        fam.append((r['ep'], 'IN-FAMILY' in out))
    time.sleep(2)
print('负局候选 %d, 新下 %d 局: %s' % (len(lost), n, ' '.join('%d%s' % (e, '(族)' if f else '') for e, f in fam)))
