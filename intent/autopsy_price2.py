# -*- coding: utf-8 -*-
# ⛔ 上一版报废: 录带的 SELL 用 1000000 当「全卖」哨兵, 我把【请求量】当成了【成交量】。
#    (引擎 _commit_unit 逐件成交并按库存夹断;且 $1 地板成交【不增加库存】—— ENGINE_READ 四)
# 本版只测无歧义的量: 逐日价格路径 + 逐日库存路径, 两个 run 对齐。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

TAPE = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105468805_35d567.json'
DEV = '/home/mio/kaggriculture/dev'
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL']


def run(path):
    os.environ['TAPE_FILE'] = TAPE
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(TAPE))['seed']))
    px, inv, opm = [], [], []
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        if step % 24 == 23:
            mk = o0.get('market') or {}
            px.append({k: (mk.get('prices') or {}).get(k) for k in ITEMS})
            inv.append({k: (mk.get('inventory') or {}).get(k) for k in ITEMS})
            opm.append(o0['farms'][1]['money'])
        g.step(act, b.agent(o1))
    return px, inv, opm


pA, iA, oA = run(DEV + '/vN22a.py')
pB, iB, oB = run(DEV + '/vN22c.py')
print('=' * 106)
print('逐日价格 (vN22a -> vN22c)。对手是录带、产量固定 => 它多赚的钱只能来自这张表。')
print('=' * 106)
print('%3s | ' % '日' + ' '.join('%-13s' % it[:11] for it in ITEMS) + '| 对手累计Δ')
for d in range(len(pA)):
    cells = []
    for it in ITEMS:
        va, vb = pA[d].get(it), pB[d].get(it)
        if va is None: cells.append('%-13s' % '-'); continue
        mark = '*' if abs((vb or 0) - (va or 0)) >= max(8, 0.25 * (va or 1)) else ' '
        cells.append(("%4d>%-4d%s" % (va, vb, mark)).ljust(13))
    print('%3d | ' % d + ' '.join(cells) + '| %+8d' % (oB[d] - oA[d]))
print()
print('=' * 106)
print('d20-28 窗口(对手 +20,341 全部发生在这里)的平均价差')
print('=' * 106)
print('%-12s %10s %10s %9s | %10s %10s %9s' %
      ('品类', 'a均价', 'c均价', '价差', 'a均库存', 'c均库存', '库存差'))
W = range(20, len(pA))
rows = []
for it in ITEMS:
    va = [pA[d].get(it) or 0 for d in W]; vb = [pB[d].get(it) or 0 for d in W]
    ia = [iA[d].get(it) or 0 for d in W]; ib = [iB[d].get(it) or 0 for d in W]
    ma, mb = sum(va)/len(va), sum(vb)/len(vb)
    rows.append((it, ma, mb, mb-ma, sum(ia)/len(ia), sum(ib)/len(ib)))
for it, ma, mb, dd, ja, jb in sorted(rows, key=lambda r: -r[3]):
    print('%-12s %10.1f %10.1f %+9.1f | %10.0f %10.0f %+9.0f  %s'
          % (it, ma, mb, dd, ja, jb, jb-ja,
             '<<< 对手在这里多赚' if dd > 5 else ('(我方多压制)' if dd < -5 else '')))
json.dump({'pA': pA, 'pB': pB, 'iA': iA, 'iB': iB, 'oA': oA, 'oB': oB},
          open('/mnt/d/kaggle/data/index/autopsy_price2_atl132.json', 'w'))
