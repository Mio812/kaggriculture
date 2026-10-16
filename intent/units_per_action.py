# -*- coding: utf-8 -*-
# 劳动账本(活体, 双方同一局):每方 动作按类型计数 · 卖出件数 · 件/生产性动作 · 日均雇工 · 日均在产格 · 日均畜。
# 问题:同样 12-13 个单位, 为什么 r5/vN22c 卖 1,300-1,700 件而 vR2 只卖 ~800?
import os, sys, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; DEV = '/home/mio/kaggriculture/dev'
VR2 = os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py')
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
PROD = ('PLANT', 'WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE', 'PLACE')
MOVE = ('NORTH', 'SOUTH', 'EAST', 'WEST')


def _game(args):
    genome, opp, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    os.environ['VR2_GENOME'] = genome
    import kagsim, grand_arena as GA
    a = GA.load_agent(VR2, 'upa_' + os.path.basename(genome).replace('.json', ''))
    b = GA.load_agent(DEV + '/' + opp, 'upo_' + opp.replace('.py', ''))
    g = kagsim.Game(int(seed))
    acts = [collections.Counter(), collections.Counter()]; sold = [collections.Counter(), collections.Counter()]
    hands = [0, 0]; crops = [0, 0]; anim = [0, 0]; days = 0
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: A = a.agent(o0)
        except Exception: A = dict(PASS)
        try: B = b.agent(o1)
        except Exception: B = dict(PASS)
        for who, act, o in ((0, A, o0), (1, B, o1)):
            f = o['farms'][who]
            ops = [act.get('farmer') or ['PASS']] + list(act.get('hands') or [])[:len(f.get('hands') or [])]
            for op in ops:
                k = op[0] if op else 'PASS'
                acts[who][k] += 1
            for m in act.get('market') or []:
                if m and m[0] == 'SELL' and len(m) > 2: sold[who][m[1]] += int(m[2])
            if i % 24 == 12:
                hands[who] += len(f.get('hands') or [])
                crops[who] += sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT')
                anim[who] += sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
        if i % 24 == 12: days += 1
        g.step(A, B)
    f = g.observe(0)['farms']
    return dict(seed=seed, opp=opp, money=[float(f[0]['money']), float(f[1]['money'])], acts=[dict(acts[0]), dict(acts[1])],
                sold=[dict(sold[0]), dict(sold[1])], hands=[hands[0] / days, hands[1] / days], crops=[crops[0] / days, crops[1] / days],
                anim=[anim[0] / days, anim[1] / days])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '4'))
    SEEDS = [1000003 + 7919 * (i + 3100) for i in range(N)]
    GEN = os.environ.get('GENOME', '/mnt/d/kaggle/data/index/cem_vr2/g_h13_p4.json')
    OPPS = os.environ.get('OPPS', 'vF1_r5.py,vN22c.py').split(',')
    P = Pool(12, maxtasksperchild=2)
    R = {o: P.map(_game, [(GEN, o, s) for s in SEEDS]) for o in OPPS}
    P.close(); P.join()
    for o in OPPS:
        rows = R[o]
        print('=' * 96); print('vR2(%s) vs %s  %d 种子  钱 我 %.0f / 对 %.0f' % (os.path.basename(GEN), o, N,
              np.mean([r['money'][0] for r in rows]), np.mean([r['money'][1] for r in rows]))); print('=' * 96)
        print('%-22s %10s %10s' % ('', 'vR2', o.replace('.py', '')))
        for lab, key in (('日均雇工', 'hands'), ('日均在产格', 'crops'), ('日均畜', 'anim')):
            print('%-22s %10.1f %10.1f' % (lab, np.mean([r[key][0] for r in rows]), np.mean([r[key][1] for r in rows])))
        tot = [sum(np.mean([r['acts'][w].get(k, 0) for r in rows]) for k in PROD) for w in (0, 1)]
        mv = [np.mean([sum(r['acts'][w].get(k, 0) for k in MOVE) for r in rows]) for w in (0, 1)]
        ps = [np.mean([r['acts'][w].get('PASS', 0) for r in rows]) for w in (0, 1)]
        sh = [np.mean([r['acts'][w].get('PICKUP', 0) + r['acts'][w].get('DROP', 0) for r in rows]) for w in (0, 1)]
        un = [np.mean([sum(r['sold'][w].values()) for r in rows]) for w in (0, 1)]
        print('%-22s %10.0f %10.0f' % ('生产性动作', tot[0], tot[1]))
        print('%-22s %10.0f %10.0f' % ('走路', mv[0], mv[1]))
        print('%-22s %10.0f %10.0f' % ('取放(PICKUP/DROP)', sh[0], sh[1]))
        print('%-22s %10.0f %10.0f' % ('空转 PASS', ps[0], ps[1]))
        print('%-22s %10.0f %10.0f' % ('卖出件数', un[0], un[1]))
        print('%-22s %10.2f %10.2f' % ('件 / 生产性动作', un[0] / max(1, tot[0]), un[1] / max(1, tot[1])))
        print('-- 生产性动作构成(件/动作的分母在哪) --')
        for k in PROD:
            v = [np.mean([r['acts'][w].get(k, 0) for r in rows]) for w in (0, 1)]
            if v[0] + v[1] > 0.5:
                print('%-22s %10.0f %10.0f' % (k, v[0], v[1]))
        print('-- 卖出构成 --')
        for it in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER'):
            v = [np.mean([r['sold'][w].get(it, 0) for r in rows]) for w in (0, 1)]
            if v[0] + v[1] > 0.5:
                print('%-22s %10.0f %10.0f' % (it, v[0], v[1]))
