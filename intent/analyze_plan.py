# 意图层三问:
#   Q1 顶尖席位之间的计划方差有多大? 小 => 存在可学的规范计划; 大 => 计划必然条件化
#   Q2 我们(vN22a)的缺口在哪一天、哪个维度打开?
#   Q3 计划真的随供给流 φ 变吗? (CONDITIONAL_PLAN 的核心假设, 至今只是纸面推导)
# ⚠️ Q1/Q3 的混淆项: 52 个席位若来自少数几支队伍, 跨席位方差 = 队伍身份而非条件化 -> 先报队伍数。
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

# ---- 混淆检查: 这 52 个席位来自几支队伍 ----
idx = json.load(open('/mnt/d/kaggle/data/index/episodes.json'))
teams = collections.Counter()
for e, s in set(map(tuple, A[:, :2].astype(int))):
    for a in (idx.get(str(e), {}).get('agents') or []):
        if a.get('seat') == s:
            teams[a.get('team') or a.get('sub')] += 1
print('=== 混淆检查 ===')
print('  52 个顶尖席位来自 %d 支不同队伍;最大一支占 %d 席 (%.0f%%)'
      % (len(teams), max(teams.values()) if teams else 0,
         100.0 * max(teams.values()) / max(1, sum(teams.values())) if teams else 0))

# ---- 我方 vN22a 同一张表 ----
DEV = '/home/mio/kaggriculture/dev'
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:12]
MINE = []
for tp in tapes:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    cur = -1
    snap = None
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if o0['day'] != cur:
            if snap is not None:
                MINE.append([cur] + snap)
            cur = o0['day']
            snap = EP.farm_snapshot(o0['farms'][0], cur)
        g.step(a.agent(o0), b.agent(o1))
M = np.array(MINE)

SNAPC = (['me_' + c for c in EP.CROPS] + ['me_' + x for x in EP.ANIM]
         + ['me_hands', 'me_quad', 'me_money', 'me_free', 'me_weed'])

print()
print('=== Q1/Q2 逐日计划轨迹(顶尖 52 席位 vs vN22a 12 局) ===')
print('%-11s %28s   %28s' % ('', '顶尖(均值 / 跨席位 CV)', 'vN22a(均值)'))
DAYS = [0, 3, 6, 9, 12, 16, 20, 25, 28]
for k in SNAPC:
    j = ci[k]
    row = '%-11s ' % k.replace('me_', '')
    top = []
    mine = []
    for d in DAYS:
        v = A[A[:, ci['day']] == d, j]
        w = M[M[:, 0] == d, 1 + SNAPC.index(k)]
        top.append('%6.0f' % v.mean() if len(v) else '     -')
        mine.append('%6.0f' % w.mean() if len(w) else '     -')
    print('%s 顶尖 %s' % (row, ' '.join(top)))
    print('%-11s vN22a %s' % ('', ' '.join(mine)))
print('  (列 = day %s)' % ' '.join('%6d' % d for d in DAYS))

print()
print('=== Q1 规范性: 跨席位变异系数 CV(d = 关键决策日) ===')
print('%-12s %8s %8s %8s %8s   %s' % ('维度', 'd3', 'd6', 'd12', 'd20', '读法'))
for k in SNAPC:
    j = ci[k]
    cvs = []
    for d in (3, 6, 12, 20):
        v = A[A[:, ci['day']] == d, j]
        cvs.append(v.std() / v.mean() if len(v) and v.mean() > 1e-9 else float('nan'))
    lab = '规范(CV<0.35)' if np.nanmean(cvs) < 0.35 else ('分散(CV>0.7)' if np.nanmean(cvs) > 0.7 else '中等')
    print('%-12s %8.2f %8.2f %8.2f %8.2f   %s' % (k.replace('me_', ''), cvs[0], cvs[1], cvs[2], cvs[3], lab))

print()
print('=== Q3 计划是否条件化于 φ(供给流/市场触底/对手构成) ===')
PHI = ['mkinv_' + i for i in EP.ITEMS] + ['op_' + c for c in EP.CROPS] + ['op_' + a for a in EP.ANIM] + ['n_shops']
TARG = ['me_STRAWBERRY', 'me_MELON', 'me_WHEAT', 'me_COW', 'me_SHEEP', 'me_hands']
print('  在【同一天】跨席位回归 目标 ~ φ, 报调整 R²(样本 %d 席位)' % len(set(map(tuple, A[:, :2]))))
print('%-14s %8s %8s %8s   %s' % ('计划维度', 'd6 R²', 'd12 R²', 'd20 R²', '最强 φ(d12)'))
for t in TARG:
    r2s = []
    best = ''
    for d in (6, 12, 20):
        S = A[A[:, ci['day']] == d]
        if len(S) < 15:
            r2s.append(float('nan')); continue
        y = S[:, ci[t]]
        X = np.column_stack([S[:, ci[p]] for p in PHI] + [np.ones(len(S))])
        Xs = (X - X.mean(0)) / np.where(X.std(0) > 1e-9, X.std(0), 1.0)
        Xs[:, -1] = 1.0
        beta, *_ = np.linalg.lstsq(Xs, y, rcond=None)
        pred = Xs @ beta
        ss = 1.0 - ((y - pred) ** 2).sum() / max(1e-9, ((y - y.mean()) ** 2).sum())
        k_ = Xs.shape[1] - 1
        adj = 1 - (1 - ss) * (len(S) - 1) / max(1, len(S) - k_ - 1)
        r2s.append(adj)
        if d == 12:
            best = PHI[int(np.argmax(np.abs(beta[:-1])))]
    print('%-14s %8.2f %8.2f %8.2f   %s' % (t.replace('me_', ''), r2s[0], r2s[1], r2s[2], best))
print('  ⚠️ φ 有 %d 维而席位只有 %d 个 => 调整 R² 会偏乐观/不稳; 这是方向性读数, 不是判据。'
      % (len(PHI), len(set(map(tuple, A[:, :2])))))
