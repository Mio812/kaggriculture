# T8: 带旋钮的同格链率 + 卖出结构, 用来解释 chain_first 为什么钱涨而件数不涨.
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
PASSACT = {'farmer': ['PASS'], 'hands': [], 'market': []}
SEEDS = [1500000, 1500037, 1500074, 1500111]
ARMS = [('A0_base', {}), ('E_P3', {'chain_first': 1}), ('I_lock', {'chain_lock': 2}),
        ('F_P1P4', {'seed_room_mode': 2, 'dig_val_mode': 1}),
        ('J_P4P3', {'dig_val_mode': 1, 'chain_first': 1})]

def run(knobs, seed):
    a = GA.load_agent(os.path.join(DEV, 'vN41a.py'), 'c')
    if knobs: a._P.update(knobs)
    g = kagsim.Game(seed)
    seq = collections.defaultdict(list); n = collections.Counter()
    for t in range(719):
        h = t % 24
        o = g.observe(0); me = o['farms'][0]
        pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
        act = a.agent(o); ops = [act.get('farmer')] + list(act.get('hands') or [])
        if h == 0: seq = collections.defaultdict(list)
        for ui, u in enumerate(ops):
            if not u: continue
            k = u[0]; p = pos[ui] if ui < len(pos) else None
            if k in MOVES or k == 'PASS': seq[ui] = []; continue
            s = seq[ui]
            if s and s[-1][0] != p: s = []
            s.append((p, k)); seq[ui] = s
            ks = [x[1] for x in s]
            n['landings'] += (1 if len(s) == 1 else 0); n['acts'] += 1
            if k == 'CARE':
                n['CARE'] += 1
                if len(ks) >= 2 and ks[-2] == 'FEED': n['F>C'] += 1
            if k == 'COLLECT_FERTILIZER':
                n['COLL'] += 1
                if len(ks) >= 3 and ks[-3] == 'FEED' and ks[-2] == 'CARE': n['F>C>COLL'] += 1
            if k == 'PLANT':
                n['PLANT'] += 1
                if len(ks) >= 2 and ks[-2] == 'HARVEST': n['H>P'] += 1
        g.step(act, PASSACT)
    tl = g.telemetry(0)
    return n, tl, g.observe(0)['farms'][0]['money']

print('%-9s %7s %7s %8s %7s %8s %8s %9s %9s %8s' % ('arm', 'CARE', 'F>C%', 'F>C>COLL%', 'PLANT', 'H>P%', '件/落脚', '卖件', '卖收入', '$/卖件'))
for lb, kn in ARMS:
    N = collections.Counter(); rev = 0; sold = 0; prod = 0; mon = 0; SB = collections.Counter()
    for s in SEEDS:
        n, tl, mo = run(kn, s); N.update(n)
        rev += tl['sell_revenue']; sold += sum(tl['sold_by_item'].values())
        prod += sum(tl['produced_by_item'].values()); mon += mo
        SB.update(tl['sold_by_item'])
    ns = len(SEEDS)
    print('%-9s %7.0f %7.0f %8.0f %7.0f %8.0f %8.2f %9.0f %9.0f %8.1f' % (
        lb, N['CARE'] / ns, 100.0 * N['F>C'] / max(1, N['CARE']), 100.0 * N['F>C>COLL'] / max(1, N['COLL']),
        N['PLANT'] / ns, 100.0 * N['H>P'] / max(1, N['PLANT']), N['acts'] / max(1, N['landings']),
        sold / ns, rev / ns, rev / max(1, sold)))
    print('          产出 %.0f  钱 %.0f  卖出: %s' % (
        prod / ns, mon / ns, '  '.join('%s %.0f' % (k[:4], v / ns) for k, v in sorted(SB.items()) if v)))
