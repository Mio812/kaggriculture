# 输局差额直方图: 我方 agent vs 全部录带(旧 12 + 新 22 + top), 双席, 真店 719 步。
# 输出: 逐局钱差分布, 以及"若整体增益 +X, 能翻几局"的曲线 —— 用来把钱差换算成天梯胜负而不是线性折分。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
import multiprocessing as mp
DEV = '/home/mio/kaggriculture/dev'
DIRS = [('old12', '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'), ('new22', '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new')]
def one(job):
    me, tp, seat = job
    os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
    a = GA.load_agent(os.path.join(DEV, me), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        g.step(a.agent(o0), b.agent(o1)) if seat == 0 else g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']; m, o = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return (os.path.basename(tp), seat, m - o)
if __name__ == '__main__':
    mes = sys.argv[1:] or ['vN22a.py']
    jobs = []
    for me in mes:
        for lab, d in DIRS:
            for tp in sorted(glob.glob(d + '/*.json')): jobs += [(me, tp, 0), (me, tp, 1)]
    with mp.Pool(4) as p: res = p.map(one, jobs)
    k = 0
    for me in mes:
        n = len(res) // len(mes); rows = res[k:k+n]; k += n
        d = sorted(r[2] for r in rows)
        w = sum(1 for x in d if x > 0)
        print('== %s : %d 局(34 录带 × 双席), 胜 %d (%.0f%%), 钱差 均 %+.0f 中位 %+.0f' % (me, len(d), w, 100*w/len(d), st.mean(d), st.median(d)))
        print('   输局差额分位(负值 = 落后多少):', ' '.join('%+.0f' % x for x in st.quantiles([x for x in d if x <= 0], n=10)))
        print('   %8s %8s %8s' % ('增益+X', '翻局数', '新胜率'))
        for X in (1000, 2000, 3000, 5000, 6800, 8500, 10000, 13000, 15000, 20000, 25000, 30000):
            nw = sum(1 for x in d if x + X > 0)
            print('   %+8d %8d %7.0f%%' % (X, nw - w, 100*nw/len(d)))
        near = [x for x in d if -8000 <= x <= 0]
        print('   落后 ≤8k 的局: %d / %d(这是"可翻"的池子)' % (len(near), len(d)))
