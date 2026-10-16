# 同局逐日现金流对照: python econ_trace.py A.py B.py seed [d_from-d_to]
# 每天每席: 日终钱 | 收入按品(件/估$: 下单时价×件, 上界) | 支出(畜/种/地/工/饲料) | 待种种子 | 麦格
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
rng = sys.argv[4] if len(sys.argv) > 4 else '0-12'
d_from, d_to = [int(x) for x in rng.split('-')]
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
FIB = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181, 6765]
ANIMAL = {'COW': 400, 'SHEEP': 500, 'GOOSE': 300}; SEED = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}; LAND = {'NE': 1000, 'SW': 2000, 'SE': 4000}
AB = {'STRAWBERRY': 'ST', 'MILK': 'MI', 'WOOL': 'WO', 'EGG': 'EG', 'MELON': 'ME', 'FERTILIZER': 'FE', 'WHEAT': 'WH'}
def fresh(): return {'rev': collections.defaultdict(lambda: [0, 0.0]), 'sp': collections.Counter()}
day_acc = [fresh(), fresh()]
def account(acc, act, obs, farm):
    px = obs['market']['prices']
    hires = farm.get('hires_today', 0)
    for o in act.get('market', []):
        if not o: continue
        k = o[0]
        if k == 'SELL': acc['rev'][o[1]][0] += o[2]; acc['rev'][o[1]][1] += o[2] * float(px.get(o[1], 0))
        elif k == 'BUY_ANIMAL': acc['sp']['畜'] += ANIMAL.get(o[1], 0) * o[2]
        elif k == 'BUY_SEED': acc['sp']['种'] += SEED.get(o[1], 0) * o[2]
        elif k == 'BUY_LAND': acc['sp']['地'] += LAND.get(o[1], 1000) if len(o) > 1 else 1000
        elif k == 'BUY_PRODUCT': acc['sp']['饲'] += o[2] * float(px.get(o[1], 25)) * 1.05
        elif k == 'HIRE': acc['sp']['工'] += FIB[min(hires, 19)]; hires += 1
def wheat_plots(farm):
    n = 0; seeds_note = ''
    for row in farm['tiles']:
        for t in row:
            if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'WHEAT': n += 1
    return n
def fmt(acc, money, seeds, nw):
    rev = ' '.join('%s%d/%d' % (AB.get(k, k[:2]), v[0], v[1]) for k, v in sorted(acc['rev'].items(), key=lambda kv: -kv[1][1]) if v[0])
    sp = ' '.join('%s%d' % (k, v) for k, v in acc['sp'].items() if v)
    sd = ' '.join('%s%d' % (AB.get(k, k[:2]), v) for k, v in (seeds or {}).items() if v)
    return '$%6d 收[%s] 支[%s] 种子[%s] 麦%d' % (money, rev, sp, sd, nw)
print('day | %s || %s' % (A, B))
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0); B1 = b.agent(o1)
    account(day_acc[0], A0, o0, o0['farms'][0]); account(day_acc[1], B1, o1, o1['farms'][1])
    g.step(A0, B1)
    if si % 24 == 23:
        d = si // 24
        if d_from <= d <= d_to:
            o0, o1 = g.observe(0), g.observe(1)
            print('%3d | %s\n    || %s' % (d, fmt(day_acc[0], o0['farms'][0]['money'], o0['private'].get('seeds'), wheat_plots(o0['farms'][0])),
                                          fmt(day_acc[1], o1['farms'][1]['money'], o1['private'].get('seeds'), wheat_plots(o1['farms'][1]))))
        day_acc = [fresh(), fresh()]
o0, o1 = g.observe(0), g.observe(1)
print('final %d vs %d' % (o0['farms'][0]['money'], o1['farms'][1]['money']))
