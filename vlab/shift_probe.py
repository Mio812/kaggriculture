"""分布漂移探针: 规划器 rollout 里对手是**外生供给流**(FAT 仓 + 单位 PASS + 市场单),
它的农场从 t0 起就冻结不动(作物照样老化/枯死, 牲畜不喂会死), 而训练标签来自**真局**(活对手)。
量一下: 同一个 t0 出发走 H 步后, 真局 vs rollout 的 (对手可见特征, V 预测) 差多少。
"""
import sys, os, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import kagsim, grand_arena as GA
import features as F
import vmodel

DEV = '/home/mio/kaggriculture/dev'
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
FAT = {'shed': {k: 1000 for k in ITEMS}, 'seeds': {}, 'inventories': []}
OPP_COLS = [i for i, n in enumerate(F.NAMES) if n.startswith('opp_') or n.startswith('otv_')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', default='1510000,1520000,1530000,1540000')
    ap.add_argument('--opp', default='v_pk58.py')
    ap.add_argument('--t0', type=int, default=240)
    ap.add_argument('--H', type=int, default=168)
    a = ap.parse_args()
    V = vmodel.load()
    print('%-9s %8s %8s %8s %8s %8s %8s' % ('seed', 'V真', 'V冻结', 'ΔV_me', 'ΔV_opp', 'Δmoney_o', 'opp特征L1'))
    for seed in [int(x) for x in a.seeds.split(',')]:
        me = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'a')
        op = GA.load_agent(os.path.join(DEV, a.opp), 'b')
        g = kagsim.Game(seed)
        for t in range(a.t0):
            g.step(me.agent(g.observe(0)), op.agent(g.observe(1)))
        ob0 = g.observe(0); oppriv = g.observe(1)['private']
        shops = list((ob0.get('town') or {}).get('unlocked_shops') or [])
        # (a) 真局续跑 H 步(新鲜基线策略, 与标签口径一致)
        kagsim.set_shop_schedule(shops); gA = kagsim.Game(seed); gA.set_state(ob0, 0, seed, oppriv); kagsim.set_shop_schedule([])
        mA = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'ca')
        for t in range(a.t0, a.t0 + a.H):
            gA.step(mA.agent(gA.observe(0)), op.agent(gA.observe(1)))
        obA = gA.observe(0)
        # (b) 规划器 rollout: FAT 对手, 单位 PASS, 市场流留空(供给模型的极端情形)
        kagsim.set_shop_schedule(shops); gB = kagsim.Game(seed); gB.set_state(ob0, 0, seed, FAT); kagsim.set_shop_schedule([])
        mB = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'cb')
        PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
        for t in range(a.t0, a.t0 + a.H):
            gB.step(mB.agent(gB.observe(0)), PASS)
        obB = gB.observe(0)
        vA = V.predict(obA); vB = V.predict(obB)
        xA, xB = F.phi(obA), F.phi(obB)
        l1 = float(np.abs(xA[OPP_COLS] - xB[OPP_COLS]).sum())
        print('%-9d %8.0f %8.0f %+8.0f %+8.0f %+8.0f %8.0f' % (
            seed, vA[0], vB[0], vB[0] - vA[0], vB[1] - vA[1],
            obB['farms'][1]['money'] - obA['farms'][1]['money'], l1))


if __name__ == '__main__':
    main()
