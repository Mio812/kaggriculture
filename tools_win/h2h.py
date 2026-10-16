# 双席配对对打: A vs B, seeds, 真店, 719 步; 打印各席胜负与钱差。用法: h2h.py A.py B.py [seed0 n]
import os, sys, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; A, B = sys.argv[1], sys.argv[2]; s0 = int(sys.argv[3]) if len(sys.argv) > 3 else 1510000; n = int(sys.argv[4]) if len(sys.argv) > 4 else 6
res = []
for i in range(n):
    seed = s0 + 10000 * i
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(DEV, A), 'c'); b = GA.load_agent(os.path.join(DEV, B), 'o'); g = kagsim.Game(seed)
        for _ in range(719):
            oa, ob = g.observe(0), g.observe(1)
            g.step(a.agent(oa), b.agent(ob)) if seat == 0 else g.step(b.agent(oa), a.agent(ob))
        f = g.observe(0)['farms']; me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
        res.append((seed, seat, me, op))
d = [r[2] - r[3] for r in res]
print('%s vs %s: %d 局(双席), 胜 %d 平 %d 负 %d, 均钱差 %+.0f ± %.0f, 均钱 %.0f vs %.0f' % (A, B, len(d), sum(1 for x in d if x > 0), sum(1 for x in d if x == 0), sum(1 for x in d if x < 0), st.mean(d), st.stdev(d) / len(d) ** 0.5, st.mean(r[2] for r in res), st.mean(r[3] for r in res)))
print('  席0:', ' '.join('%+d' % (r[2] - r[3]) for r in res if r[1] == 0)); print('  席1:', ' '.join('%+d' % (r[2] - r[3]) for r in res if r[1] == 1))
