# 本地同款时段切分: vN12p vs 磁带, 固定店, 每 3 天段增量差(我-对)
import sys, os, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12p.py'; opps = (sys.argv[2] if len(sys.argv) > 2 else 'vT_kenjo158.py,vPK_iulian_s2821_99k.py').split(',')
rows = []
for opp in opps:
    for k in range(6):
        seed = 1510000 + 10000 * k
        for seat in (0, 1):
            a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed)
            per = []
            for si in range(720):
                o0, o1 = g.observe(0), g.observe(1)
                if si % 24 == 23: per.append((o0['farms'][seat]['money'], o0['farms'][1 - seat]['money']))
                A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1); g.step(A0, A1)
            of = g.observe(0); per.append((of['farms'][seat]['money'], of['farms'][1 - seat]['money']))
            rows.append((opp, per))
def inc(p, d, s): return p[d][s] - (p[d - 3][s] if d >= 3 else 0)
for opp in opps:
    rs = [r[1] for r in rows if r[0] == opp]
    print('%s vs %s (%d 局): 每 3 天段 我增|对增' % (cand, opp, len(rs)))
    print('  ' + '  '.join('d%02d-%02d %5.0f|%5.0f' % (max(0, d - 2), d, st.mean(inc(p, d, 0) for p in rs), st.mean(inc(p, d, 1) for p in rs)) for d in range(2, 30, 3)))
