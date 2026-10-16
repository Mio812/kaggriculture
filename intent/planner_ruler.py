# 把 0906 被「量不出它的尺子」毙掉的规划器,放到今天的 68 局尺子上重测。
#
# 为什么值得重测(RUNS L1096-1098 + PLANNER_LANE.md):
#   当年判决 = 12 录带上 +2,375 ± ~2,200(1.08σ),门 G2 要 +4k => 不过 => 归实验场。
#   同样的逐局方差, 68 局的 SE = 2200/sqrt(68/12) ≈ 920 => 同一个效应会是 ≈2.6σ。
#   且 PLANNER_LANE 一·2 的神谕实验早已写明: 全程 rollout 选优 +4,694/局,
#   而【任何固定重打分平均为负】(6 方案 −107~−326) —— 这正是 0907-0909 全部失败的方法族。
#
# 口径: PLANNER_ROLL_PER_STEP=4 = 确定性(README「量东西用」), 不受多进程争抢影响。
#       ⚠️ 合法性(actTimeout)必须另用时间盒模式单测 —— 本脚本只判增益, 不判合法。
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
    path, is_plan, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    sys.path.insert(0, PLAN)
    if is_plan:
        os.environ['PLANNER_MODE'] = 'L'
        os.environ['PLANNER_SEED_MODE'] = 'honest'
        os.environ['PLANNER_ROLL_PER_STEP'] = '4'
        os.environ['PLANNER_VERBOSE'] = '0'
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    nh = sold = 0
    errs = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0) if seat == 0 else a.agent(o1)
        except Exception:
            errs += 1
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op and op[0] == 'HARVEST':
                nh += 1
        for mo in (act.get('market') or []):
            if mo and len(mo) > 2 and mo[0] == 'SELL' and isinstance(mo[1], str) and mo[1] != 'FERTILIZER':
                sold += int(mo[2])
        if seat == 0:
            g.step(act, b.agent(o1))
        else:
            g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return (me - op, nh, sold, errs)


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = games()
    n = len(G)
    MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
    print('尺子 n=%d 局, MDE=%.0f。规划器 = L/live/honest/rps=4(确定性测量口径)' % (n, MDE), flush=True)
    P = Pool(procs)
    out = {}
    for name, path, isp in (('vN22a', DEV + '/vN22a.py', False),
                            ('planner_L', PLAN + '/planner_agent.py', True)):
        t0 = time.time()
        r = P.map(_w, [(path, isp, tp, s) for tp, s in G])
        d = np.array([x[0] for x in r], dtype=np.float64)
        out[name] = d
        e = sum(x[3] for x in r)
        nh = float(np.mean([x[1] for x in r])); sd = float(np.mean([x[2] for x in r]))
        print('%-10s 钱差均 %+8.0f  胜 %2d/%d (%.1f%%)  收获 %.0f 次 卖 %.0f 件 (%.2f 件/次)  异常 %d  [%.0fs]'
              % (name, d.mean(), int((d > 0).sum()), n, 100 * (d > 0).mean(), nh, sd, sd / max(1, nh), e,
                 time.time() - t0), flush=True)
    dd = out['planner_L'] - out['vN22a']
    se = dd.std(ddof=1) / math.sqrt(n)
    print()
    print('=== 配对判决 ===')
    print('  规划器 − vN22a = %+.0f ± %.0f  (%.2fσ)   %s'
          % (dd.mean(), se, abs(dd.mean()) / se, '**过 MDE 4372**' if dd.mean() > MDE else '未过 MDE'))
    print('  逐局赢 %d/%d;胜率 %.1f%% -> %.1f%%'
          % (int((dd > 0).sum()), n, 100 * (out['vN22a'] > 0).mean(), 100 * (out['planner_L'] > 0).mean()))
    print('  对照: 当年 12 录带上是 +2,375 ± ~2,200(1.08σ), 门 G2 +4k 不过 -> 归实验场')
    json.dump({k: list(v) for k, v in out.items()}, open('/mnt/d/kaggle/data/index/planner_ruler_0909.json', 'w'))
