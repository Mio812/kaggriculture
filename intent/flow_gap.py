# 计划的【流量侧】: 产量/销量/采购 —— keiz 的 +34% 件数就在这里, 存量侧已证实我们和顶尖几乎一样。
# ⚠️ 口径警告: 顶尖席位打的是 2,700+ 对手, vN22a 打的是同段位录带; 共享市场 => 价格与钱不可直接比。
#    可比的是【我方自己的物量】(种了多少、收了多少、卖了多少件), 那与对手强弱无关。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import extract_plan as EP
import kagsim, grand_arena as GA

z = np.load('/mnt/d/kaggle/data/intent/top_plans.npz', allow_pickle=True)
A, COLS = z['A'], [str(c) for c in z['cols']]
ci = {c: i for i, c in enumerate(COLS)}
nseat = len(set(map(tuple, A[:, :2].astype(int))))

# ---- vN22a 的同一张流量表 ----
DEV = '/home/mio/kaggriculture/dev'
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:12]
mine = collections.defaultdict(list)
for tp in tapes:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    sold = collections.Counter(); planted = harv = bw = bf = 0
    maxhands = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        maxhands = max(maxhands, len(o0['farms'][0].get('hands') or []))
        act = a.agent(o0)
        for mo in (act.get('market') or []):
            if not mo or len(mo) < 3 or not isinstance(mo[1], str):
                continue
            q = int(mo[2])
            if mo[0] == 'SELL':
                sold[mo[1]] += q
            elif mo[0] == 'BUY_PRODUCT':
                bw += q if mo[1] == 'WHEAT' else 0
                bf += q if mo[1] == 'FERTILIZER' else 0
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if not op:
                continue
            if op[0] == 'PLANT':
                planted += 1
            elif op[0] == 'HARVEST':
                harv += 1
        g.step(act, b.agent(o1))
    for i in EP.ITEMS:
        mine['sold_' + i].append(sold[i])
    mine['sold_TOTAL'].append(sum(sold.values()))
    mine['planted'].append(planted)
    mine['harvested'].append(harv)
    mine['buy_wheat'].append(bw)
    mine['buy_fert'].append(bf)
    mine['max_hands'].append(maxhands)

# ---- 顶尖: 整局合计(按席位求和再跨席位平均) ----
def top_total(col):
    j = ci[col]
    per = []
    for e, s in set(map(tuple, A[:, :2].astype(int))):
        m = (A[:, 0] == e) & (A[:, 1] == s)
        per.append(A[m, j].sum())
    return np.array(per)


print('=== 整局物量对照(顶尖 %d 席位 vs vN22a %d 局) ===' % (nseat, len(tapes)))
print('⚠️ 只比【我方自己的物量】—— 与对手强弱无关;钱和价格因共享市场不可比')
print('%-14s %10s %10s %10s   %s' % ('量', '顶尖均', 'vN22a均', '差', '倍率'))
tot_top = np.zeros(nseat)
for i in EP.ITEMS:
    t = top_total('sold_' + i)
    m = np.array(mine['sold_' + i], dtype=float)
    tot_top += t
    if t.mean() < 1 and m.mean() < 1:
        continue
    print('%-14s %10.0f %10.0f %+10.0f   %.2fx' % (
        '卖 ' + i, t.mean(), m.mean(), m.mean() - t.mean(),
        m.mean() / t.mean() if t.mean() > 0 else float('nan')))
m = np.array(mine['sold_TOTAL'], dtype=float)
print('%-14s %10.0f %10.0f %+10.0f   %.2fx  <= keiz 那个 +34%% 的口径'
      % ('卖 合计', tot_top.mean(), m.mean(), m.mean() - tot_top.mean(), m.mean() / tot_top.mean()))
for col, lab in (('planted', '种植次数'), ('harvested', '收获次数'),
                 ('buy_wheat', '买麦'), ('buy_fert', '买肥')):
    t = top_total(col)
    mm = np.array(mine[col], dtype=float)
    print('%-14s %10.0f %10.0f %+10.0f   %.2fx' % (
        lab, t.mean(), mm.mean(), mm.mean() - t.mean(), mm.mean() / t.mean() if t.mean() > 0 else float('nan')))
print('%-14s %10s %10.0f' % ('峰值雇工', '(见下)', np.mean(mine['max_hands'])))

# 雇工: h0 快照恒为 0(雇工每晚消失), 改用每日峰值
print()
print('=== 小麦存量轨迹(存量侧唯一差得大的维度)===')
zci = ci['me_WHEAT']
print('%-8s %8s %8s' % ('day', '顶尖格数', 'vN22a格数'))
import extract_plan as _EP2
SNAP = (['me_' + c for c in _EP2.CROPS] + ['me_' + x for x in _EP2.ANIM]
        + ['me_hands', 'me_quad', 'me_money', 'me_free', 'me_weed'])
for d in (0, 3, 6, 9, 12, 16, 20, 25, 28):
    v = A[A[:, ci['day']] == d, zci]
    print('%-8d %8.1f %8s' % (d, v.mean() if len(v) else 0, '(见 analyze_plan)'))
print()
print('=== 顶尖卖货日程 ===')
print('顶尖每日卖出件数(跨席位均):')
for d0 in range(0, 30, 3):
    v = []
    for d in range(d0, min(d0 + 3, 30)):
        S = A[A[:, ci['day']] == d]
        if len(S):
            v.append(sum(S[:, ci['sold_' + i]].mean() for i in EP.ITEMS))
    if v:
        print('  d%02d-%02d  %6.1f 件/天' % (d0, min(d0 + 2, 29), np.mean(v)))
