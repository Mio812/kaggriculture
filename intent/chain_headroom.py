# 写同格链之前先量【还剩多少可捞】: 收完一格之后, 那格多久被重新种上? 谁种的?
#   如果 vN22a 已经大比例做到「同一单位当场补种」, 那这条链没有空间, 不值得写。
# 口径: 只统计非 ongoing 作物(麦/瓜/胡萝卜)的 HARVEST —— 只有它们收完格子会空(引擎 L467)。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
ONG = ('STRAWBERRY', 'TOMATO')
ARMS = [('vN22a', DEV + '/vN22a.py', {}),
        ('seed_ahead(今天测过)', DEV + '/vNF1.py', {'seed_ahead': 2})]
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:6]

for name, path, kn in ARMS:
    gaps = []
    same_unit = 0
    n_free = 0
    never = 0
    seed_miss = 0
    for tp in tapes:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(path, 'c')
        for k, v in kn.items():
            a._P[k] = v
        b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        pend = {}          # tile -> (空出的步, 空出时是哪个单位收的)
        for i in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            tl = o0['farms'][0]['tiles']
            units = [tuple(o0['farms'][0]['farmer'])] + [tuple(h) for h in o0['farms'][0]['hands']]
            seeds = (o0.get('private') or {}).get('seeds') or {}
            act = a.agent(o0)
            ops = [act.get('farmer')] + list(act.get('hands') or [])
            for j, op in enumerate(ops):
                if not op or j >= len(units):
                    continue
                ux, uy = units[j]
                t = tl[uy][ux]
                if op[0] == 'HARVEST' and isinstance(t, dict) and t.get('kind') == 'PLANT' \
                        and t.get('crop') not in ONG:
                    pend[(ux, uy)] = (i, j)
                    n_free += 1
                    if sum(seeds.values()) <= 0:
                        seed_miss += 1
                elif op[0] == 'PLANT' and (ux, uy) in pend:
                    st, who = pend.pop((ux, uy))
                    gaps.append(i - st)
                    if who == j:
                        same_unit += 1
            g.step(act, b.agent(o1))
        never += len(pend)
    gaps = np.array(gaps) if gaps else np.array([0])
    print('%-22s 收完空出 %4d 格 | 被补种 %4d (%.0f%%) | 其中同一单位 %4d (%.0f%%)'
          % (name, n_free, len(gaps), 100.0 * len(gaps) / max(1, n_free),
             same_unit, 100.0 * same_unit / max(1, len(gaps))))
    print('%-22s 补种延迟 中位 %.0f 步 均 %.1f 步 | ≤1 步内 %.0f%% | 从没补种 %d 格 | 收时手上无种子 %d 次'
          % ('', np.median(gaps), gaps.mean(), 100.0 * (gaps <= 1).mean(), never, seed_miss))
    print('%-22s 顶尖基准: 补种延迟 2.9h(=2.9 步), 1 小时内补种 91.8%%' % '')
    print()
