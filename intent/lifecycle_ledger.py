# -*- coding: utf-8 -*-
# 生命周期账本(活体, 双方同局):每方按作物 —— 种植次数 · 收获次数 · 收获件数(HARVEST 时该格 yield_units) · 死亡(在产格变杂草/空)
#   · 件/种植;按畜种 —— 畜·日 · 收获件 · 件/畜·日 · 施肥/照料次数。回答:同样的动作数, 为什么 vN22c 的件数是 vR2 的 1.4 倍。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; DEV = '/home/mio/kaggriculture/dev'
VR2 = os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py')
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
ANIM = ('GOOSE', 'COW', 'SHEEP')


def _game(args):
    genome, opp, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    os.environ['VR2_GENOME'] = genome
    import kagsim, grand_arena as GA
    a = GA.load_agent(VR2, 'lc_' + os.path.basename(genome).replace('.json', ''))
    b = GA.load_agent(DEV + '/' + opp, 'lco_' + opp.replace('.py', ''))
    g = kagsim.Game(int(seed))
    C = [collections.Counter(), collections.Counter()]
    prev = [None, None]
    for i in range(719):
        obs = [g.observe(0), g.observe(1)]
        try: A = a.agent(obs[0])
        except Exception: A = dict(PASS)
        try: B = b.agent(obs[1])
        except Exception: B = dict(PASS)
        for who, act in ((0, A), (1, B)):
            f = obs[who]['farms'][who]; T = f['tiles']; d = i // 24
            units = [(act.get('farmer') or ['PASS'], tuple(f['farmer']))] + list(zip(act.get('hands') or [], [tuple(h) for h in f.get('hands') or []]))
            for op, pos in units:
                if not op: continue
                t = T[pos[1]][pos[0]]
                if op[0] == 'PLANT' and len(op) > 1:
                    C[who]['plant_' + op[1]] += 1
                elif op[0] == 'HARVEST' and isinstance(t, dict):
                    if t.get('kind') == 'PLANT':
                        c = t.get('crop'); y = int(t.get('yield_units', 0)); age = d - int(t.get('planted_day', d))
                        fyd = {'WHEAT': 2, 'CARROT': 2, 'TOMATO': 8, 'STRAWBERRY': 10, 'MELON': 10}[c]
                        if y > 0 and age >= fyd:
                            C[who]['harv_' + c] += 1; C[who]['units_' + c] += y
                        else:
                            C[who]['harv0_' + c] += 1
                    elif t.get('animal'):
                        k = t['animal']; y = int(t.get('yield_units', 0))
                        if y > 0: C[who]['harv_' + k] += 1; C[who]['units_' + k] += y
                        else: C[who]['harv0_' + k] += 1
                elif op[0] in ('FERTILIZE', 'CARE', 'FEED', 'WATER') and isinstance(t, dict):
                    key = t.get('crop') or t.get('animal') or '?'
                    C[who][op[0][:4] + '_' + key] += 1
            # 死亡:上一步在产(PLANT)的格这一步成了 WEED/None(排除刚被 HARVEST 的非 ongoing 格 —— 近似:只数变 WEED 的)
            if prev[who] is not None and i % 24 == 0:
                for y, row in enumerate(T):
                    for x, t in enumerate(row):
                        p = prev[who][y][x]
                        if isinstance(p, dict) and p.get('kind') == 'PLANT' and isinstance(t, dict) and t.get('kind') == 'WEED':
                            C[who]['dead_' + p.get('crop', '?')] += 1
                        if isinstance(p, dict) and p.get('animal') and not (isinstance(t, dict) and t.get('animal')):
                            C[who]['escape_' + p['animal']] += 1
            if i % 24 == 0:
                prev[who] = [list(r) for r in T]
                for row in T:
                    for t in row:
                        if isinstance(t, dict) and t.get('animal'): C[who]['adays_' + t['animal']] += 1
        g.step(A, B)
    f = g.observe(0)['farms']
    return dict(seed=seed, money=[float(f[0]['money']), float(f[1]['money'])], C=[dict(C[0]), dict(C[1])])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '4'))
    SEEDS = [1000003 + 7919 * (i + 3100) for i in range(N)]
    GEN = os.environ.get('GENOME', '/mnt/d/kaggle/data/index/cem_vr2/g_h13_p4.json')
    opp = os.environ.get('OPP', 'vN22c.py')
    P = Pool(12, maxtasksperchild=2)
    R = P.map(_game, [(GEN, opp, s) for s in SEEDS]); P.close(); P.join()
    m = lambda w, k: np.mean([r['C'][w].get(k, 0) for r in R])
    print('vR2(%s) vs %s  %d 种子  钱 我 %.0f / 对 %.0f' % (os.path.basename(GEN), opp, N, np.mean([r['money'][0] for r in R]), np.mean([r['money'][1] for r in R])))
    print('%-11s | %6s %6s %6s %6s %6s %6s %7s | %6s %6s %6s %6s %6s %6s %7s' % ('作物', '种', '收', '空收', '件', '死', '肥', '件/种', '种', '收', '空收', '件', '死', '肥', '件/种'))
    for c in CROPS:
        v = [(m(w, 'plant_' + c), m(w, 'harv_' + c), m(w, 'harv0_' + c), m(w, 'units_' + c), m(w, 'dead_' + c), m(w, 'FERT_' + c)) for w in (0, 1)]
        if v[0][0] + v[1][0] < 0.5: continue
        print('%-11s | %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %7.2f | %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %7.2f' % (
            c, *v[0], v[0][3] / max(1, v[0][0]), *v[1], v[1][3] / max(1, v[1][0])))
    print('%-11s | %6s %6s %6s %6s %6s %6s %7s | %6s %6s %6s %6s %6s %6s %7s' % ('畜', '畜日', '收', '空收', '件', '逃', '照料', '件/畜日', '畜日', '收', '空收', '件', '逃', '照料', '件/畜日'))
    for k in ANIM:
        v = [(m(w, 'adays_' + k), m(w, 'harv_' + k), m(w, 'harv0_' + k), m(w, 'units_' + k), m(w, 'escape_' + k), m(w, 'CARE_' + k)) for w in (0, 1)]
        if v[0][0] + v[1][0] < 0.5: continue
        print('%-11s | %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %7.2f | %6.0f %6.0f %6.0f %6.0f %6.0f %6.0f %7.2f' % (
            k, *v[0], v[0][3] / max(1, v[0][0]), *v[1], v[1][3] / max(1, v[1][0])))
    for c in CROPS:
        w0 = m(0, 'WATE_' + c); w1 = m(1, 'WATE_' + c)
        if w0 + w1 > 0.5: print('浇水 %-10s 我 %5.0f 对 %5.0f' % (c, w0, w1))
