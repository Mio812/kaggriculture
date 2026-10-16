# -*- coding: utf-8 -*-
"""dl4.py - 下载本次诊断所需的 4 局回放。硬闸: 最多 4 次 GET, 0 次 ListEpisodes。

  * 短 UA 'Mozilla/5.0' (长 Chrome UA 会拿到空 body)
  * 间隔 >= 2.2 s
  * 落盘 /mnt/d/kaggle/data/live_gold/  (每日预算守卫按这里的文件数计)
  * 已存在的文件跳过, 不消耗预算
"""
import json
import os
import sys
import time

import requests

EPS = ['105870797', '105828238', '105827275', '105820809']
OUT_DIR = '/mnt/d/kaggle/data/live_gold'
HARD_CAP = 4


def main():
    tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
    s = requests.Session()
    s.headers.update({'User-Agent': 'Mozilla/5.0',
                      'Content-Type': 'application/json',
                      'Authorization': 'Bearer ' + tok})
    os.makedirs(OUT_DIR, exist_ok=True)
    used = 0
    for ep in EPS:
        fp = os.path.join(OUT_DIR, '%s.json' % ep)
        if os.path.exists(fp) and os.path.getsize(fp) > 100000:
            print('[skip] %s already cached (%.1f MB)' % (ep, os.path.getsize(fp) / 1e6))
            continue
        if used >= HARD_CAP:
            print('[stop] hard cap %d reached' % HARD_CAP)
            break
        t0 = time.time()
        r = s.get('https://www.kaggleusercontent.com/episodes/%s.json' % ep, timeout=240)
        used += 1
        if r.status_code == 429:
            print('[dl] 429 -> STOP. used=%d' % used)
            break
        if r.status_code != 200 or len(r.content) < 100000:
            print('[dl] FAIL ep %s HTTP %d len %d (budget consumed)' % (ep, r.status_code, len(r.content)))
            time.sleep(2.4)
            continue
        with open(fp, 'wb') as f:
            f.write(r.content)
        print('[dl] %s  %.1f MB  %.1f s  (GET #%d)' % (ep, len(r.content) / 1e6, time.time() - t0, used))
        sys.stdout.flush()
        time.sleep(2.4)
    print('[done] GET calls used this run = %d' % used)
    # 立刻做一次最小体检, 免得后面才发现坏文件
    for ep in EPS:
        fp = os.path.join(OUT_DIR, '%s.json' % ep)
        if not os.path.exists(fp):
            print('  %s MISSING' % ep)
            continue
        try:
            rep = json.load(open(fp))
            info = rep.get('info') or {}
            print('  %s steps=%d seed=%s teams=%s rewards=%s statuses=%s' % (
                ep, len(rep.get('steps') or []), info.get('seed'), info.get('TeamNames'),
                rep.get('rewards'), rep.get('statuses')))
        except Exception as e:
            print('  %s PARSE FAIL %s' % (ep, e))


if __name__ == '__main__':
    main()
