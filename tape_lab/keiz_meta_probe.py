# -*- coding: utf-8 -*-
"""keiz_meta_probe.py — 只读: 报 6 局 keiz 回放的元信息(席位/队名/seed/rewards/步数/店), 0 API。"""
import json
import os

EPS = ['105458810', '105475520', '105462264', '105451841', '105475530', '105468610']
SRC = '/mnt/d/kaggle/data/live_gold'

for ep in EPS:
    p = os.path.join(SRC, ep + '.json')
    with open(p) as f:
        rep = json.load(f)
    info = rep.get('info') or {}
    steps = rep['steps']
    names = info.get('TeamNames')
    seat = None
    for i, n in enumerate(names or []):
        if 'keiz' in str(n).lower():
            seat = i
    shops = list((((steps[-1][0].get('observation') or {}).get('town')) or {}).get('unlocked_shops') or [])
    a_keiz = [steps[t][seat].get('action') for t in range(1, 720)] if seat is not None else []
    nnone = sum(1 for a in a_keiz if a is None)
    print('%s seat=%s names=%r seed=%s nsteps=%d rewards=%r statuses=%r none_actions=%d shops=%r' % (
        ep, seat, names, info.get('seed'), len(steps), rep.get('rewards'), rep.get('statuses'), nnone, shops))
    if a_keiz:
        print('    a[0]=%r' % (a_keiz[0],))
