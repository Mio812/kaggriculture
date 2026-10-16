# -*- coding: utf-8 -*-
# 按 episode id 拉回放到 /mnt/d/kaggle/data/ladder_<sub>/(预算:≤20 局/日, 间隔 2 s, 429 即停);token 从 ~/.kaggle/access_token 读, 绝不打印。
# 用法: python tools/fetch_eps.py <sub_id> <ep_id> [<ep_id> ...]
import os, sys, time, requests
SUB = int(sys.argv[1]); EPS = [int(x) for x in sys.argv[2:]]
OUT = '/mnt/d/kaggle/data/ladder_%d' % SUB; os.makedirs(OUT, exist_ok=True)
tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Authorization': 'Bearer ' + tok})
n = 0
for ep in EPS:
    fp = OUT + '/%d.json' % ep
    if os.path.exists(fp) and os.path.getsize(fp) > 100000:
        print('已有', fp); continue
    r = ses.get('https://www.kaggleusercontent.com/episodes/%d.json' % ep, timeout=120)
    if r.status_code == 429:
        print('429 限速, 停在第 %d 局' % n); break
    if r.status_code == 200 and len(r.content) > 100000:
        open(fp, 'wb').write(r.content); n += 1; print('下载 %d: %.1f MB' % (ep, len(r.content) / 1e6))
    else:
        print('失败 %d: HTTP %d, %d 字节' % (ep, r.status_code, len(r.content)))
    time.sleep(2)
print('本次新下 %d 局' % n)
