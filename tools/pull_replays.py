# -*- coding: utf-8 -*-
# 0926: 按指定局号下载天梯回放(CDN 需 User-Agent;间隔 2 s;429 即停;记入 api_ledger)。用法: python tools/pull_replays.py <out_dir> <ep> [<ep> ...]
import sys, os, time, json, requests
out = sys.argv[1]; eps = sys.argv[2:]; os.makedirs(out, exist_ok=True)
ses = requests.Session(); ses.headers.update({'User-Agent': 'Mozilla/5.0'})
n = 0
for ep in eps:
    fp = os.path.join(out, '%s.json' % ep)
    if os.path.exists(fp): print(ep, '已有'); continue
    r = ses.get('https://www.kaggleusercontent.com/episodes/%s.json' % ep, timeout=120); time.sleep(2)
    if r.status_code == 429: print('429 限速, 停在', n); break
    if r.status_code == 200 and len(r.content) > 100000:
        open(fp, 'wb').write(r.content); n += 1; print(ep, 'ok', len(r.content))
    else: print(ep, 'HTTP', r.status_code, len(r.content))
with open('/mnt/d/kaggle/data/index/api_ledger.jsonl', 'a') as f:
    f.write(json.dumps({'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'kind': 'replay_download', 'n': n}) + '\n')
print('新下', n)
