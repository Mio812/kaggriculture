# -*- coding: utf-8 -*-
# 0927 按指定局号拉回放(USER「拉取对局中输的对局看是新的对手吗」);UA + Bearer, 间隔 2 s, 429 即停;token 读文件不打印。
#   用法: python tools/fetch_eps_list.py <sub_id>:<ep>[,<ep>...] ...
import os, sys, time, requests
tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0', 'Authorization': 'Bearer ' + tok})
n = 0
for arg in sys.argv[1:]:
    sub, eps = arg.split(':'); out = '/mnt/d/kaggle/data/ladder_%s' % sub; os.makedirs(out, exist_ok=True)
    for ep in eps.split(','):
        f = '%s/%s.json' % (out, ep)
        if os.path.exists(f): print('  已有', ep); continue
        r = ses.get('https://www.kaggleusercontent.com/episodes/%s.json' % ep, timeout=120)
        if r.status_code == 429: print('⚠ 429 限速, 停在第 %d 局' % n); sys.exit(0)
        if r.status_code == 200 and len(r.content) > 100000: open(f, 'wb').write(r.content); n += 1; print('  下载', ep, len(r.content) // 1024, 'KB')
        else: print('  失败', ep, r.status_code, len(r.content))
        time.sleep(2)
print('共下载 %d 局' % n)
