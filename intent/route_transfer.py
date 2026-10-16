# -*- coding: utf-8 -*-
# 判决性实验: r5(天梯 2396)的强度到底在【路线】里还是在【反应】里?
#
# 设计要点: 同一局里重放自己录下的动作是同义反复。必须【换局重放】。
#   ① r5 活体 vs vN22c 在种子 s 上打一局, 录下 r5 的 719 步动作 => 基线
#   ② 把这条路线当固定 agent, 在【别的种子】上对 vN22c 重放 => 迁移
#   ③ 同种子重放 = 仪器自检(必须逐美元复现 ①, 否则录制/重放有 bug)
#
# 读法:
#   迁移 ≈ 活体  => 强度在路线里 => 直接搜路线是对的杠杆(我们现在是搜估值常数)
#   迁移 << 活体 => 强度在反应里 => 路线搜索这条不用开
# 已知先验(memory/kaggri-pitfalls 三·2):反应式高手的录像离开原对局即崩(CropDusta −$93k);
#   但 r5 自称「农场+市场动作来自录制路线」, 所以它应该是这条先验的例外 —— 正是要验的点。
import os, sys, json, math, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
ROUTE_DIR = '/mnt/d/kaggle/data/index/r5_routes'


def _play(args):
    """mode='live' : r5 活体; mode='frozen': 用 route_seed 录下的路线重放。
       返回 (我方 vN22c 的钱 − 对手的钱, 录下的路线 或 None)。r5 固定坐席 1。"""
    mode, seed, route_seed, want_route = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    me = GA.load_agent(DEV + '/vN22c.py', 'm')
    route = None
    if mode == 'live':
        opp = GA.load_agent(DEV + '/vF1_r5.py', 'o')
    else:
        route = json.load(open(os.path.join(ROUTE_DIR, 'r5_%d.json' % route_seed)))
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    g = kagsim.Game(int(seed))
    rec = []
    for t in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        a = me.agent(o0)
        if mode == 'live':
            try:
                b = opp.agent(o1)
            except Exception:
                b = dict(PASS)
        else:
            b = route[t] if t < len(route) else dict(PASS)
        if want_route:
            rec.append(b)
        g.step(a, b)
    f = g.observe(0)['farms']
    return f[0]['money'] - f[1]['money'], (rec if want_route else None)


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(ROUTE_DIR, exist_ok=True)
    NS = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    SEEDS = [1000003 + 7919 * i for i in range(NS)]
    P = Pool(12)

    print('① r5 活体 vs vN22c —— 录路线(%d 局)' % NS, flush=True)
    live = P.map(_play, [('live', s, None, True) for s in SEEDS])
    for s, (d, rec) in zip(SEEDS, live):
        json.dump(rec, open(os.path.join(ROUTE_DIR, 'r5_%d.json' % s), 'w'))
    L = np.array([x[0] for x in live], float)      # vN22c − r5, 负 = r5 赢
    print('   vN22c 对 r5 活体: 胜 %d/%d = %.1f%%   钱差 %+.0f'
          % (int((L > 0).sum()), NS, 100.0 * (L > 0).mean(), L.mean()), flush=True)

    print('② 仪器自检: 同种子重放(必须逐美元复现)', flush=True)
    same = P.map(_play, [('frozen', s, s, False) for s in SEEDS])
    S = np.array([x[0] for x in same], float)
    bad = int((np.abs(S - L) > 1e-6).sum())
    print('   %d/%d 局逐美元相同 %s' % (NS - bad, NS, 'OK' if bad == 0 else '⛔ 录制/重放有 bug'), flush=True)

    print('③ 换局重放(路线来自别的种子)', flush=True)
    jobs = [(s, rs) for s in SEEDS for rs in SEEDS if rs != s][:NS * 4]
    fr = P.map(_play, [('frozen', s, rs, False) for s, rs in jobs])
    F = np.array([x[0] for x in fr], float)
    print(flush=True)
    print('=' * 84)
    print('%-28s %10s %10s %14s' % ('', 'vN22c 胜率', '局数', 'vN22c 钱差均值'))
    print('=' * 84)
    print('%-28s %9.1f%% %10d %+14.0f' % ('对 r5【活体】', 100.0 * (L > 0).mean(), len(L), L.mean()))
    print('%-28s %9.1f%% %10d %+14.0f' % ('对 r5【同局重放】(自检)', 100.0 * (S > 0).mean(), len(S), S.mean()))
    print('%-28s %9.1f%% %10d %+14.0f' % ('对 r5【换局重放】', 100.0 * (F > 0).mean(), len(F), F.mean()))
    print()
    dl = F.mean() - L.mean()
    se = math.sqrt(F.var(ddof=1) / len(F) + L.var(ddof=1) / len(L))
    print('  换局 − 活体 = %+.0f ± %.0f (%.2f sigma)' % (dl, se, abs(dl) / se if se else 0))
    print()
    if dl > 0:
        print('  ⇒ 路线换局后【变弱】(我方钱差上升) => 强度有相当部分在【反应】里')
    else:
        print('  ⇒ 路线换局后不弱 => 强度在【路线】里 ⇒ 直接搜路线是对的杠杆')
    json.dump({'live': list(L), 'same': list(S), 'frozen': list(F)},
              open('/mnt/d/kaggle/data/index/route_transfer.json', 'w'))
