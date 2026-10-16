# -*- coding: utf-8 -*-
# 日更链 7b:从 ladder_readout 落的 rows.json 里挑【还没下载】的我方天梯对局(对手钱 >0, 最新优先, ≤MAX 局/日), 拉回放 → ep_autopsy 抽对手带入活对手池。
# token 读 ~/.kaggle/access_token, 绝不打印;429 即停。用法: python tools/fetch_new_eps.py <sub_id> [max=15]
import os, sys, json, time, glob, subprocess, hashlib, requests
SUB = int(sys.argv[1]); MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 15
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; AN = '/mnt/d/kaggle/data/analysis'; PY = '/home/mio/lz/bin/python'
rows = json.load(open(OUT + '/rows.json')); rows.sort(key=lambda r: r['end'], reverse=True)
picks = [r for r in rows if (r['opp_reward'] or 0) > 0 and not os.path.exists(OUT + '/%d.json' % r['ep'])][:MAX]
tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Authorization': 'Bearer ' + tok})
n = 0; new = []
for r in picks:
    rr = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % r['ep'], timeout=120)
    if rr.status_code == 429:
        print('⚠ 429 限速, 停在第 %d 局' % n); break
    if rr.status_code == 200 and len(rr.content) > 100000:
        open(OUT + '/%d.json' % r['ep'], 'wb').write(rr.content); n += 1; new.append(r)
    time.sleep(2)
fam = 0
for r in new:
    out = subprocess.run([PY, 'intent/ep_autopsy.py', OUT + '/%d.json' % r['ep'], str(r['my_reward'])], capture_output=True, text=True, cwd='/mnt/d/kaggle/kaggriculture').stdout
    fam += ('IN-FAMILY' in out)
pool = glob.glob(AN + '/ladder_opp_tapes_mine/*.json')
def h144(t):
    h = hashlib.md5()
    for a in t[:144]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode()); h.update(b';')
    return h.hexdigest()[:16]
infam = sum(1 for f in pool if h144(json.load(open(f))['tape']) == '32a8009f6bfee618')
lost = [r for r in new if (r['my_reward'] or 0) < (r['opp_reward'] or 0)]
print('新下 %d 局(候选 %d, 上限 %d);其中我方负 %d 局: %s' % (n, len(picks), MAX, len(lost), ' '.join('%s@%.0f' % (str(r['opp_team'])[:12], r['opp_score'] or 0) for r in lost)))
print('活对手池 %d 条(精确同族 %d);回放目录 %s' % (len(pool), infam, OUT))
