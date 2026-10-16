# 2x2 组合验证: {基座 vN22a | vN22c(CEM 周转参数)} x {无规划器 | L/live 规划器}
#
# 今日仅有的两个正向、且机制不重叠:
#   CEM 周转参数   +5,944 ± 2,368(2.51σ, 一半来自搜索集)  —— 改基座评分
#   规划器 L/live  +2,148 ± 1,048(2.05σ, 零选择性膨胀)   —— 基座之上加前瞻
# 「以 CEM 参数为基座的规划器」从未测过。若可加则 ≈ +8,092(⚠️ 未测前不得引用)。
#
# 复用: vN22a 与 planner(vN22a) 的逐局结果取自 planner_ruler_0909.json(同一批 68 局同顺序)。
# 口径: 规划器 rps=4 = 确定性【测量】口径, 非天梯合法形态(实测 p95 1,386ms > actTimeout)。
import os, sys, json, glob, time, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
PLAN = '/mnt/d/kaggle/kaggriculture/ladder_planner'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'


def games():
    A = sorted(glob.glob(OURBAND + '/*.json'))
    B = [f for f in sorted(glob.glob(NEWPOOL + '/*.json')) if '765581' not in os.path.basename(f)]
    return [(f, s) for f in A for s in (0, 1)] + [(f, s) for f in B for s in (0, 1)]


def _w(args):
    path, base_for_planner, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    sys.path.insert(0, PLAN)
    if base_for_planner:
        os.environ['PLANNER_MODE'] = 'L'
        os.environ['PLANNER_SEED_MODE'] = 'honest'
        os.environ['PLANNER_ROLL_PER_STEP'] = '4'
        os.environ['PLANNER_ME'] = base_for_planner
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    errs = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0) if seat == 0 else a.agent(o1)
        except Exception:
            errs += 1
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        if seat == 0:
            g.step(act, b.agent(o1))
        else:
            g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return (me - op, errs)


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = games()
    n = len(G)
    MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
    old = json.load(open('/mnt/d/kaggle/data/index/planner_ruler_0909.json'))
    R = {'vN22a': np.array(old['vN22a']), 'planner(vN22a)': np.array(old['planner_L'])}
    print('尺子 n=%d, MDE=%.0f。复用 vN22a / planner(vN22a);新跑 vN22c / planner(vN22c)' % (n, MDE), flush=True)
    P = Pool(procs)
    for name, path, bp in (('vN22c', DEV + '/vN22c.py', None),
                           ('planner(vN22c)', PLAN + '/planner_agent.py', DEV + '/vN22c.py')):
        t0 = time.time()
        r = P.map(_w, [(path, bp, tp, s) for tp, s in G])
        R[name] = np.array([x[0] for x in r], dtype=np.float64)
        print('  %-16s 跑完, 异常 %d  [%.0fs]' % (name, sum(x[1] for x in r), time.time() - t0), flush=True)
    print()
    print('%-16s %9s %8s %8s' % ('臂', '钱差均', '胜/68', '胜率'))
    for k in ('vN22a', 'vN22c', 'planner(vN22a)', 'planner(vN22c)'):
        d = R[k]
        print('%-16s %+9.0f %5d/%d %7.1f%%' % (k, d.mean(), int((d > 0).sum()), n, 100 * (d > 0).mean()))
    print()
    print('=== 配对(全部 vs vN22a) ===')
    for k in ('vN22c', 'planner(vN22a)', 'planner(vN22c)'):
        dd = R[k] - R['vN22a']
        se = dd.std(ddof=1) / math.sqrt(n)
        print('  %-16s %+8.0f ± %-6.0f (%.2fσ)  %s'
              % (k, dd.mean(), se, abs(dd.mean()) / se, '**过 MDE**' if dd.mean() > MDE else '未过 MDE'))
    print()
    print('=== 可加性检验 ===')
    a1 = (R['vN22c'] - R['vN22a']).mean()
    a2 = (R['planner(vN22a)'] - R['vN22a']).mean()
    both = (R['planner(vN22c)'] - R['vN22a']).mean()
    dd = R['planner(vN22c)'] - R['vN22a']
    se = dd.std(ddof=1) / math.sqrt(n)
    print('  单独: CEM %+.0f | 规划器 %+.0f | 若可加应为 %+.0f' % (a1, a2, a1 + a2))
    print('  实测组合 %+.0f ± %.0f  => 交互项 %+.0f (%s)'
          % (both, se, both - (a1 + a2), '协同' if both > a1 + a2 else '抵消'))
    json.dump({k: list(v) for k, v in R.items()}, open('/mnt/d/kaggle/data/index/combo_0909.json', 'w'))
