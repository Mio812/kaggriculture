# 一格作物的【真实全周期工时】(含移动) —— LP 的 363 次种植在物理上做得到吗?
#
# 问题(USER 0909): 7,466 工时是零和账本。若一个草莓周期含移动真实耗时 40 个动作,
#   物理上限就是 7,466/40 = 186 次种植, 那 LP 的 363 次就是伪命题。
#
# 方法(第一性, 不参照对手): 在真实对局里逐格追踪生命周期。
#   直接成本 = 落在该格上的 PLANT/WATER/FERTILIZE/HARVEST/DIG 动作数
#   移动摊销 = 全局 MOVE 工时 / 全局非移动生产性动作数(每个生产动作平均要走几步)
#   全周期成本 = 直接成本 x (1 + 移动摊销)
# ⚠️ 摊销是【平均】口径: 它假设移动均匀分摊给所有生产动作。真实几何下不同作物的分摊不同,
#    这里只给量级与物理上限, 不作精确归因。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
TILEOPS = ('PLANT', 'WATER', 'FERTILIZE', 'HARVEST', 'DIG')
ANIMOPS = ('FEED', 'CARE', 'COLLECT_FERTILIZER')
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:8]

cyc = collections.defaultdict(list)      # crop -> [该周期的直接动作数]
cyc_units = collections.defaultdict(list)
n_move = n_prod = n_anim = n_pass = n_other = 0
n_hours = 0
open_cycle = {}                          # (tape, x, y) -> [crop, acts, units_got]

for tp in tapes:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    open_cycle.clear()
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        f = o0['farms'][0]
        tl = f['tiles']
        units = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
        act = a.agent(o0)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        for j, op in enumerate(ops):
            if not op:
                continue
            n_hours += 1
            k = op[0]
            if k in MOVES:
                n_move += 1
                continue
            if k == 'PASS':
                n_pass += 1
                continue
            if k in ANIMOPS:
                n_anim += 1
                continue
            if k not in TILEOPS:
                n_other += 1
                continue
            n_prod += 1
            if j >= len(units):
                continue
            key = (tp,) + units[j]
            t = tl[units[j][1]][units[j][0]]
            if k == 'PLANT':
                open_cycle[key] = [op[1] if len(op) > 1 else '?', 1, 0]
            elif key in open_cycle:
                open_cycle[key][1] += 1
                if k == 'HARVEST' and isinstance(t, dict):
                    open_cycle[key][2] += t.get('yield_units', 0) or 0
                    cd = {'WHEAT': 0, 'CARROT': 0, 'MELON': 0}      # 非 ongoing: 收完格空 => 周期结束
                    if open_cycle[key][0] in cd:
                        c, ac, u = open_cycle[key]
                        cyc[c].append(ac); cyc_units[c].append(u)
                        del open_cycle[key]
                elif k == 'DIG':
                    c, ac, u = open_cycle.pop(key)
                    cyc[c].append(ac); cyc_units[c].append(u)
        g.step(act, b.agent(o1))
    # 局末未闭合的周期(ongoing 作物 / 还没收的)也计入, 标记未闭合
    for key, (c, ac, u) in list(open_cycle.items()):
        cyc[c + '(未闭合)'].append(ac); cyc_units[c + '(未闭合)'].append(u)

ng = float(len(tapes))
amort = n_move / float(max(1, n_prod + n_anim))
print('=== 全局工时分解(vN22a, %d 条录带均) ===' % len(tapes))
print('  总工时 %.0f | MOVE %.0f (%.0f%%) | 作物动作 %.0f | 畜牧动作 %.0f | PASS %.0f | 其它 %.0f'
      % (n_hours / ng, n_move / ng, 100.0 * n_move / n_hours, n_prod / ng, n_anim / ng, n_pass / ng, n_other / ng))
print('  **移动摊销 = MOVE / (作物+畜牧动作) = %.2f 步/生产动作**' % amort)
print()
print('=== 一格作物的全周期工时(含移动摊销) ===')
print('%-18s %7s %9s %9s %11s %11s' % ('作物', '周期数', '直接动作', '产出件', '含移动总工时', '件/工时'))
tot_cyc = 0
for c in sorted(cyc, key=lambda x: -len(cyc[x])):
    n = len(cyc[c]); d = np.mean(cyc[c]); u = np.mean(cyc_units[c])
    full = d * (1 + amort)
    tot_cyc += n
    print('%-18s %7d %9.1f %9.2f %11.1f %11.3f' % (c, n / ng, d, u, full, u / max(1e-9, full)))
print()
print('=== 物理上限:7,466 工时能支撑几次种植? ===')
for c in ('WHEAT', 'STRAWBERRY', 'MELON'):
    if c not in cyc:
        continue
    full = np.mean(cyc[c]) * (1 + amort)
    print('  纯种 %-11s 全周期 %5.1f 工时 -> 上限 %4.0f 次种植/局' % (c, full, 7466.0 / full))
print('  LP 最优解要求 363 次种植;vN22a 实际 160 次')
print('  ⚠️ 上限是「全部工时只用于该作物」的理想值, 未扣畜牧(%.0f h)、卖货、建棚与 PASS(%.0f h)'
      % (n_anim / ng, n_pass / ng))
