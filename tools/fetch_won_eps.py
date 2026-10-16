# -*- coding: utf-8 -*-
# 拉【胜局】回放(0919, USER「单看分分辨不出提升」⇒ 真局配对尺要有胜局才不偏):按对手分降序取 ≤MAX 局, ep_autopsy 抽对手带入活对手池(与负局同一池, 尺子逐局配对)。
#   用法: python tools/fetch_won_eps.py <sub_id> [max=10]   ⚠️ 计入 20 局/日回放预算
import os, sys, json, time, subprocess, requests
SUB = int(sys.argv[1]); MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 10
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; PY = '/home/mio/lz/bin/python'
rows = json.load(open(OUT + '/rows.json'))
lost = sorted([r for r in rows if (r['my_reward'] or 0) > (r['opp_reward'] or 0) and (r['opp_reward'] or 0) > 0], key=lambda r: -(r['opp_score'] or 0))
picks = [r for r in lost if not os.path.exists(OUT + '/%d.json' % r['ep'])][:MAX]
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
print('胜局候选 %d, 新下 %d 局: %s' % (len(lost), n, ' '.join('%d%s' % (e, '(族)' if f else '') for e, f in fam)))
