# 量「原子化 PLANT 校验」造成的静默损失。
# 引擎 interpreter L915-930: 某作物本步的 PLANT 请求数 > 手上种子数 => 该作物的【全部】请求被丢弃。
#   => 派出去的单位当步什么也没干(等于 PASS), 工时白烧, 且一棵都没种上。
# vN22a 的拍卖每轮派一个单位, 而 pools['PLANT_x'] 每步只算一次、轮次之间不递减 => 结构上会超发。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:8]

req_tot = collections.Counter()      # 发出的 PLANT 请求数
lost_tot = collections.Counter()     # 被原子校验整批丢弃的请求数
steps_bad = 0
steps_any = 0
for tp in tapes:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        seeds = (o0.get('private') or {}).get('seeds') or {}
        act = a.agent(o0)
        dem = collections.Counter()
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op and len(op) >= 2 and op[0] == 'PLANT':
                dem[op[1]] += 1
        if dem:
            steps_any += 1
            bad = False
            for c, n in dem.items():
                req_tot[c] += n
                if n > seeds.get(c, 0):
                    lost_tot[c] += n          # 整批丢弃
                    bad = True
            if bad:
                steps_bad += 1
        g.step(act, b.agent(o1))

ng = float(len(tapes))
print('=== 原子化 PLANT 校验的静默损失(vN22a, %d 条录带) ===' % len(tapes))
print('%-12s %10s %10s %8s' % ('作物', '请求/局', '被整批丢/局', '丢弃率'))
R = L = 0
for c in sorted(req_tot, key=lambda x: -req_tot[x]):
    r, l = req_tot[c] / ng, lost_tot[c] / ng
    R += r; L += l
    print('%-12s %10.1f %10.1f %7.0f%%' % (c, r, l, 100.0 * l / max(1e-9, r)))
print('%-12s %10.1f %10.1f %7.0f%%' % ('合计', R, L, 100.0 * L / max(1e-9, R)))
print()
print('  发出 PLANT 的步数 %.0f/局, 其中触发整批丢弃的 %.0f 步 (%.0f%%)'
      % (steps_any / ng, steps_bad / ng, 100.0 * steps_bad / max(1, steps_any)))
print('  => 白烧工时 ≈ %.0f h/局;实测种植成功 160 次/局, LP 最优要 363 次' % L)
