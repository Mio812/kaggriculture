# 产出审计: python yield_audit.py A.py B.py seed —— 双席: 麦收割统计(次数/每次件数/收割 age/施肥占比) + 动物损失(产出夜顶格 6 件/未喂/未照料)
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}; INT = {'COW': 2, 'SHEEP': 3, 'GOOSE': 1}; FIRST = {'COW': 8, 'SHEEP': 6, 'GOOSE': 4}
W = {0: [], 1: []}; AN = {0: collections.Counter(), 1: collections.Counter()}
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0); B1 = b.agent(o1)
    day, hour = si // 24, si % 24
    for seat, o, act in ((0, o0, A0), (1, o1, B1)):
        f = o['farms'][seat]
        units = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
        acts = [act.get('farmer')] + list(act.get('hands', []))
        for pos, ac in zip(units, acts):
            if ac and ac[0] == 'HARVEST':
                t = f['tiles'][pos[1]][pos[0]]
                if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'WHEAT':
                    W[seat].append((t.get('yield_units', 0), day - t.get('planted_day', day), t.get('fertilized_until_day', -1) >= day - 2))
        if hour == 23:
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict) and t.get('animal'):
                        sp = t['animal']; age = day + 1 - t.get('placed_day', day) - FIRST[sp]
                        prod_tonight = age >= 0 and age % INT[sp] == 0
                        if prod_tonight:
                            AN[seat]['产出夜'] += 1
                            if t.get('yield_units', 0) >= MAXH[sp]: AN[seat]['产出夜顶格(丢)'] += 1
                            if not t.get('fed_today'): AN[seat]['产出夜未喂(无奖励)'] += 1
                        if not t.get('fed_today'): AN[seat]['未喂'] += 1
                        if not t.get('cared_today'): AN[seat]['未照料'] += 1
                        AN[seat]['动物日'] += 1
    g.step(A0, B1)
for seat, nm in ((0, A), (1, B)):
    w = W[seat]
    if w:
        n = len(w); yu = sum(x[0] for x in w) / n; ag = sum(x[1] for x in w) / n; fe = sum(1 for x in w if x[2]) / n
        dist = collections.Counter(x[0] for x in w)
        print('== %s 席 %d 麦: 收割 %d 次, 每次 %.2f 件(合计 %d), 收割 age 均 %.1f, 施过肥 %.0f%%, 件数分布 %s' % (nm, seat, n, yu, sum(x[0] for x in w), ag, 100 * fe, dict(sorted(dist.items()))))
    print('   动物: %s' % dict(AN[seat]))
