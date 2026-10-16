# -*- coding: utf-8 -*-
# 对手是录带 => 它的 SELL 订单逐条固定, 产量也固定。
# => 对手多赚的 +20,341 只能来自【成交价】, 而价格只由市场库存决定, 我方是唯一的另一个供给源。
# 精确分解: 对手收入差 = Σ_品类 (对手卖出件数) x (价格差)。本脚本把价格路径与我方逐品类卖出量都记下来。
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
    my_sell = collections.Counter()      # 我方逐品类卖出件数
    op_sell = collections.Counter()      # 对手逐品类卖出件数
    px_sum = collections.defaultdict(float)   # 对手卖出时的成交价 x 件数
    inv_end = {}
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        oact = b.agent(o1)
        mk = o0.get('market') or {}
        px = mk.get('prices') or {}
        for mo in (act.get('market') or []):
            if mo and mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                my_sell[mo[1]] += int(mo[2])
        for mo in (oact.get('market') or []):
            if mo and mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                n = int(mo[2]); it = mo[1]
                op_sell[it] += n
                px_sum[it] += n * float(px.get(it) or 0)
        g.step(act, oact)
        if step == 718:
            inv_end = dict((mk.get('inventory') or {}))
    f = g.observe(0)['farms']
    return my_sell, op_sell, px_sum, inv_end, f[0]['money'], f[1]['money']


msA, osA, pxA, ivA, meA, opA = run(DEV + '/vN22a.py')
msB, osB, pxB, ivB, meB, opB = run(DEV + '/vN22c.py')
print('=' * 108)
print('我方钱 %d -> %d (%+d)   |   对手钱 %d -> %d (%+d)' % (meA, meB, meB - meA, opA, opB, opB - opA))
print('=' * 108)
print('%-12s | %15s | %19s | %s' % ('品类', '对手卖出(件)', '对手均价 a -> c', '对手收入差 ≈ 件x价差'))
tot = 0.0
rows = []
for it in ITEMS:
    na, nb = osA.get(it, 0), osB.get(it, 0)
    if na == 0 and nb == 0: continue
    pa = pxA[it] / na if na else 0.0
    pb = pxB[it] / nb if nb else 0.0
    rev = pxB[it] - pxA[it]
    tot += rev
    rows.append((it, na, nb, pa, pb, rev))
for it, na, nb, pa, pb, rev in sorted(rows, key=lambda r: -r[5]):
    print('%-12s | %6d -> %-6d | %8.1f -> %-8.1f | %+10.0f   %s'
          % (it, na, nb, pa, pb, rev, '<<< 主因' if abs(rev) > 3000 else ''))
print('%-12s | %15s | %19s | %+10.0f  (实测对手钱差 %+d)' % ('合计', '', '', tot, opB - opA))
print()
print('=' * 108)
print('我方逐品类卖出件数 —— 谁被我们放弃了压制')
print('=' * 108)
print('%-12s %9s %9s %9s | %11s %11s | %s' % ('品类', 'a卖', 'c卖', 'Δ', 'a终库存', 'c终库存', '库存Δ(c-a)'))
for it in ITEMS:
    a_, b_ = msA.get(it, 0), msB.get(it, 0)
    ia, ib = ivA.get(it, 0), ivB.get(it, 0)
    if a_ == 0 and b_ == 0 and ia == ib: continue
    print('%-12s %9d %9d %+9d | %11d %11d | %+8d  %s'
          % (it, a_, b_, b_ - a_, ia, ib, ib - ia,
             '⛔ 少卖 => 库存低 => 对手价高' if (b_ - a_) < -30 else ''))
json.dump({'msA': dict(msA), 'msB': dict(msB), 'osA': dict(osA), 'osB': dict(osB),
           'pxA': dict(pxA), 'pxB': dict(pxB), 'ivA': ivA, 'ivB': ivB},
          open('/mnt/d/kaggle/data/index/autopsy_price_atl132.json', 'w'))
