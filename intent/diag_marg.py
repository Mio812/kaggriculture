# -*- coding: utf-8 -*-
# 边际价为什么反而变差? 代码里那行排障注释预言了这个失败模式:
#   「排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 => 全天不照料,
#     而当日实际成交均价 $35」 —— ref_px_mode=2(取 max(现价,24h均价)) 就是为了挡这个。
# 我把 px() 整个换成边际价 => 等于把这道护栏拆了: 奶一到悬崖, CARE/FEED 估值一起塌。
# 验:数 CARE / FEED / COLLECT_FERTILIZER / HARVEST / PLANT 的次数。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:6]

def run(path, knobs):
    C = collections.Counter(); tot = 0.0
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(path, 'c')
        for k, v in knobs: a._P[k] = v
        b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        for _ in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            act = a.agent(o0)
            for op in [act.get('farmer')] + list(act.get('hands') or []):
                if op: C[op[0]] += 1
            for mo in (act.get('market') or []):
                if mo and mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                    C['sell_' + mo[1]] += min(int(mo[2]), 10000)
            g.step(act, b.agent(o1))
        f = g.observe(0)['farms']
        tot += f[0]['money'] - f[1]['money']
    n = float(len(TAPES))
    return {k: v / n for k, v in C.items()}, tot / n

A, mA = run(DEV + '/vN22c.py', [])
B, mB = run(DEV + '/vN22d.py', [('px_marg', 1)])
print('%d 条录带均值。钱差 vN22c %+.0f -> marg_raw %+.0f' % (len(TAPES), mA, mB))
print('%-24s %10s %10s %10s' % ('动作/卖出', 'vN22c', 'marg_raw', 'Δ%'))
for k in sorted(set(A) | set(B), key=lambda x: -(A.get(x, 0) + B.get(x, 0))):
    a_, b_ = A.get(k, 0.0), B.get(k, 0.0)
    if max(a_, b_) < 3: continue
    print('%-24s %10.1f %10.1f %+9.1f%%  %s' % (k, a_, b_, 100.0 * (b_ - a_) / max(1e-9, a_),
          '<<<' if abs(b_ - a_) / max(1e-9, a_) > 0.20 else ''))
