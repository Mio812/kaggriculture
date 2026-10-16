# -*- coding: utf-8 -*-
# 录带强度榜:所有有席位的前 100 录带(原生席位, 无护栏)vs r5 / vN22c 各 N 个全新种子;按活体钱差排序落地 tape_rank.json。
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from tape_live import _g
AN = '/mnt/d/kaggle/data/analysis'
if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '16'))
    SEEDS = [1000003 + 7919 * (i + 5000) for i in range(N)]
    OPPS = os.environ.get('OPPS', 'vF1_r5.py,vN22c.py').split(',')
    AG = '/mnt/d/kaggle/kaggriculture/dev_vT1.py'
    os.environ['VT_GUARD'] = os.environ.get('VT_GUARD', '0')
    tapes = []
    for d in os.environ.get('DIRS', 'ladder_opp_tapes_top100,ladder_opp_tapes_top,ladder_opp_tapes_new').split(','):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = json.load(open(f))
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                tapes.append((f, j))
    print('录带 %d 条 × 对手 %s × %d 种子' % (len(tapes), OPPS, N), flush=True)
    P = Pool(12, maxtasksperchild=4); t0 = time.time()
    jobs = [(f, o, s, AG) for f, _ in tapes for o in OPPS for s in SEEDS]
    res = P.map(_g, jobs, chunksize=4); P.close(); P.join()
    rows = []; k = 0
    for f, j in tapes:
        r = {}
        for o in OPPS:
            me = np.array([res[k + i][0] for i in range(N)]); op = np.array([res[k + i][1] for i in range(N)]); k += N
            r[o] = dict(diff=float((me - op).mean()), win=int((me > op).sum()), me=float(me.mean()))
        rows.append(dict(file=f, seat=j['seat'], name=j.get('name'), bank=j.get('bank'), day=j.get('day'), h144=None, res=r))
    rows.sort(key=lambda r: -sum(r['res'][o]['diff'] for o in OPPS))
    print('%-22s 席 %-14s %7s | %s' % ('录带', '队伍', '原bank', '  '.join('%-24s' % (o.replace('.py', '') + ' 钱差/胜') for o in OPPS)))
    for r in rows[:30]:
        print('%-22s %d %-14s %7.0f | %s' % (os.path.basename(r['file'])[:22], r['seat'], (r['name'] or '')[:14], r['bank'] or 0,
              '  '.join('%+8.0f %2d/%d            ' % (r['res'][o]['diff'], r['res'][o]['win'], N) for o in OPPS)))
    json.dump(rows, open(os.environ.get('RANK_OUT', '/mnt/d/kaggle/data/index/tape_rank.json'), 'w'), ensure_ascii=False)
    print('[%.0fs] 落地 tape_rank.json' % (time.time() - t0))
