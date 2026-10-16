# T4: 逐小时 —— 空地 vs 手上种子, 判定「播种被种子卡住」还是「被竞价卡住」.
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
PASSACT = {'farmer': ['PASS'], 'hands': [], 'market': []}
ARMS = [('vN22a', 'vN22a.py'), ('v48', 'v48_agent.py'), ('pk58', 'v_pk58.py'), ('ik', 'v_ik.py'), ('r5s4', 'v_r5s4pkg.py')]
SEEDS = [1500000, 1500037, 1500074, 1500111]

def run(fname, seed):
    a = GA.load_agent(os.path.join(DEV, fname), 'c')
    g = kagsim.Game(seed)
    c = collections.Counter()
    freeh = []   # 每小时空地数
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]; tiles = me['tiles']; sd = o['private']['seeds']
        F = 0; pens = 0
        for y in range(10):
            for x in range(10):
                tl = tiles[y][x]
                if tl is None and (x, y) not in SHED: F += 1
                elif isinstance(tl, dict) and tl.get('kind') in ('COOP', 'PASTURE') and not tl.get('animal'): pens += 1
        freeh.append(F)
        S = sum(sd.values()); SW = sd.get('WHEAT', 0)
        act = a.agent(o)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        np_ = sum(1 for u in ops if u and u[0] == 'PLANT')
        c['hours'] += 1
        if F > 0:
            c['h_free'] += 1
            c['tileh_free'] += F
            if S == 0:
                c['h_free_noseed'] += 1; c['tileh_free_noseed'] += F     # 有地没种 = 种子卡
            else:
                c['h_free_seed'] += 1; c['tileh_free_seed'] += F         # 有地有种
                if np_ == 0 and h <= 20: c['h_free_seed_noplant'] += 1   # 有地有种还不种 = 竞价卡
            if SW == 0: c['h_free_nowheatseed'] += 1; c['tileh_free_nowheatseed'] += F
        c['plants'] += np_
        c['seedstock'] += S; c['wseedstock'] += SW; c['pens_empty'] += pens
        g.step(act, PASSACT)
    return c, freeh

print('%-7s %8s %8s %8s %8s %8s %8s %8s %8s' % ('', '空地h', '空地tileh', '有地无种h', '有地无麦种h', '有地有种h', '有地有种没种h', '均种子存量', '均麦种存量'))
for lb, fn in ARMS:
    A = collections.Counter()
    for s in SEEDS:
        c, _ = run(fn, s)
        A.update(c)
    n = len(SEEDS)
    print('%-7s %8.0f %8.0f %8.0f %8.0f %8.0f %8.0f %8.2f %8.2f' % (
        lb, A['h_free'] / n, A['tileh_free'] / n, A['h_free_noseed'] / n, A['h_free_nowheatseed'] / n,
        A['h_free_seed'] / n, A['h_free_seed_noplant'] / n, A['seedstock'] / A['hours'], A['wseedstock'] / A['hours']))
    print('        其中 tile-h: 无种 %.0f | 无麦种 %.0f | 有种 %.0f ; 播种 %.0f ; 均空栏 %.2f' % (
        A['tileh_free_noseed'] / n, A['tileh_free_nowheatseed'] / n, A['tileh_free_seed'] / n,
        A['plants'] / n, A['pens_empty'] / A['hours']))
