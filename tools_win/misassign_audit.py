# 错派审计: 每个工作动作前的连续走步长 L 与「走动开始时最近的空闲(PASS)单位到该格距离」比较; 多走 = L - min_idle_dist(>0 时)   cand vs opp seed
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1]; opp = sys.argv[2] if len(sys.argv) > 2 else 'vT_kenjo158.py'; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1520000
a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed)
hist = []  # per step: (positions list, actions list)
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1); A0 = a.agent(o0); A1 = b.agent(o1)
    f = o0['farms'][0]; units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]; acts = [A0.get('farmer')] + list(A0.get('hands') or [])
    hist.append((units, [ac[0] if ac else 'PASS' for ac in acts])); g.step(A0, A1)
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
B = collections.defaultdict(lambda: collections.Counter())
for si, (units, acts) in enumerate(hist):
    d = si // 24; bk = 'd%02d' % (d // 6 * 6)
    for ui, ac in enumerate(acts):
        if ac in MOVES or ac == 'PASS' or ui >= len(units): continue
        # 回溯该单位连续走步
        L = 0; t = si - 1
        while t >= 0 and t // 24 == d and ui < len(hist[t][1]) and hist[t][1][ui] in MOVES: L += 1; t -= 1
        if L == 0: B[bk]['work_nowalk'] += 1; continue
        t0 = t + 1  # 走动开始的小时
        tgt = units[ui]; pos0, acts0 = hist[t0]
        idle = [dist for uj, (pu, aj) in enumerate(zip(pos0, acts0)) if uj != ui and aj == 'PASS' for dist in [abs(pu[0] - tgt[0]) + abs(pu[1] - tgt[1])]]
        B[bk]['work_walk'] += 1; B[bk]['L'] += L
        if idle:
            md = min(idle); B[bk]['had_idle'] += 1
            if md < L: B[bk]['extra'] += L - md; B[bk]['misassigned'] += 1
print('%s vs %s seed %d: 按 6 天段: 工作动作(先走|不走) | 平均走长 | 有空闲单位时的错派数 | 多走步数(错派合计)' % (cand, opp, seed))
for bk in sorted(B):
    c = B[bk]; print('  %s 工作 %3d|%3d  走长 %.2f  错派 %3d/%3d  多走 %3d' % (bk, c['work_walk'], c['work_nowalk'], c['L'] / max(1, c['work_walk']), c['misassigned'], c['had_idle'], c['extra']))
