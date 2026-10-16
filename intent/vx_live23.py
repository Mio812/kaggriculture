# -*- coding: utf-8 -*-
# vX 开发用快尺:23 局我方真实对手同种子(+可选新种子), 候选 vs 参照 vT4_feelB80 并排。用法: python intent/vx_live23.py <agent.py> [ENV=..,..] [NSEED]
import sys, json, glob, os
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import agent_vs_pool as AVP
from multiprocessing import Pool
AN = '/mnt/d/kaggle/data/analysis'
ag = sys.argv[1]; env = {}
for kv in (sys.argv[2] if len(sys.argv) > 2 else '').split(','):
    if '=' in kv:
        k, v = kv.split('=', 1); env[k] = v
NS = int(sys.argv[3]) if len(sys.argv) > 3 else 0
FRESH = [1000003 + 7919 * (i + 9000) for i in range(NS)]
pool = sorted(f for d in ('ladder_opp_tapes_mine', 'ladder_opp_tapes_high') for f in glob.glob(AN + '/' + d + '/*.json'))
metas = [json.load(open(p)) for p in pool]
if __name__ == '__main__':
    jobs = []
    for p, m in zip(pool, metas):
        for s in [int(m['seed'])] + FRESH:
            jobs.append((ag, '', json.dumps(env), p, s)); jobs.append(('/home/mio/kaggriculture/dev/vT4_feelB80.py', '', '{}', p, s))
    P = Pool(8, maxtasksperchild=20); res = P.map(AVP._g, jobs, chunksize=1); P.close(); P.join()
    a = res[0::2]; b = res[1::2]; k = 1 + NS
    same_a = [a[i * k] for i in range(len(pool))]; same_b = [b[i * k] for i in range(len(pool))]
    for tag, rs in ((os.path.basename(ag), a), ('vT4_feelB80', b)):
        W = sum(1 for me, op in rs if me > op); print('%-14s %d 局: 胜 %d/%d (%.1f%%) 我方均钱 %.0f 对手均钱 %.0f 均差 %+.0f' % (tag, len(rs), W, len(rs), 100.0 * W / len(rs), sum(me for me, op in rs) / len(rs), sum(op for me, op in rs) / len(rs), sum(me - op for me, op in rs) / len(rs)))
    print('同种子逐局 我/对手 k:', ' '.join('%s:%.0f/%.0f' % ((m['name'] or '')[:5], me / 1000, op / 1000) for m, (me, op) in zip(metas, same_a)))
