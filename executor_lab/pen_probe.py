# (c) 取消棚位预留为什么亏: 量畜栏离仓的距离与建栏时点. 逐日记 [畜栏/鸡舍格到最近仓格的曼哈顿距离] 均值与结构数.
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
SHED = [(4, 4), (5, 4), (4, 5), (5, 5)]
TAPES = [t for t in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json')) if '105472346' in t or '105480369' in t]
ARMS = [('vN22a', 'vN22a.py', {}), ('r5s4', 'v_r5s4pkg.py', {})]


def run(f, kn, tp):
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(os.path.join(DEV, f), 'c')
    if kn: a._P.update(kn)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tp))['seed'])
    snap = {}
    for t in range(719):
        o = g.observe(0)
        if t % 24 == 12:
            ti = o['farms'][0]['tiles']; ds = []; nan = 0
            for y in range(10):
                for x in range(10):
                    c = ti[y][x]
                    if isinstance(c, dict) and c.get('kind') in ('PASTURE', 'COOP'):
                        ds.append(min(abs(x - sx) + abs(y - sy) for sx, sy in SHED))
                        if c.get('animal'): nan += 1
            snap[t // 24] = (st.mean(ds) if ds else 0.0, len(ds), nan)
        g.step(a.agent(o), b.agent(g.observe(1)))
    return snap


R = {lb: [run(f, kn, tp) for tp in TAPES] for lb, f, kn in ARMS}
print('%-10s %s' % ('日', ' '.join('%9s' % ('d%d' % d) for d in (4, 8, 12, 16, 20, 25, 29))))
for lb, _, _ in ARMS:
    for what, idx in (('栏均距仓', 0), ('结构数', 1), ('在栏畜', 2)):
        print('%-10s %s' % ('%s %s' % (lb, what),
              ' '.join('%9.2f' % st.mean(s[d][idx] for s in R[lb]) for d in (4, 8, 12, 16, 20, 25, 29))))
