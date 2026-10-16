"""V 训练数据生成器。

一个 job = (对手, 城 seed, 我方变体, 分支日 d_b):
  1. 新 Game(seed), 我方 = 变体(vN22a + _W / _P 覆写), 对手 = 指定 agent, 跑到 step 24*d_b;
  2. 检查点: obs=observe(0), opp_private=observe(1)['private'], shops=town.unlocked_shops;
     新 Game(seed) + set_shop_schedule(shops) + set_state(obs, 0, seed, opp_private)  —— 引擎恒等(identity_check 模式 A 全 0);
  3. **重新加载基线 agent(vN22a, _W=())** 续跑到 719 —— 与规划器 rollout 每条都 load_agent 的口径一致;
     对手对象**不重载**(它已经打过前缀, 状态一致 = 真局的对手);
  4. 沿续跑轨迹在 (day>=max(3,d_b), day<=27) 的 h0 + 每日 2 个随机小时取状态, 标签 = 终局钱 − 当前钱。

一次 job ≈ 1 局的算力, 产出 3*(28-d_b) 个状态。
"""
import os, sys, json, time, argparse, random, glob
import numpy as np
import multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DEV = '/home/mio/kaggriculture/dev'
CPPSIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/home/mio/kaggriculture/tools'
PLANSEARCH = '/mnt/d/kaggle/kaggriculture/plansearch'
TAPE_DIRS = ('/mnt/d/kaggle/data/analysis/ladder_opp_tapes', '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new')
OUT_DIR = '/mnt/d/kaggle/data/vlab'
N_STEPS = 719
ME = 'vN22a.py'

# ---------------------------------------------------------------- 变体
def variant_specs():
    """base + 16 条 W1 结构化方向 + 两个第一夜搜索候选(旋钮字典)。"""
    out = [('base', 'W', ())]
    k = 0
    for i in range(8):
        for sgn in (1.0, -0.6):
            out.append(('W1_%d_%s' % (i, '+' if sgn > 0 else '-'), 'W', tuple((1.0 if j == i else 0.0) * sgn for j in range(8))))
            k += 1
    for nm in ('cand_g19i10', 'cand_g17i12'):
        p = os.path.join(PLANSEARCH, nm + '.json')
        if os.path.exists(p):
            out.append((nm.replace('cand_', ''), 'P', json.load(open(p))))
    return out


VARIANTS = variant_specs()
VNAMES = [v[0] for v in VARIANTS]

# ---------------------------------------------------------------- 对手
def tape_list():
    out = []
    for d in TAPE_DIRS:
        for p in sorted(glob.glob(os.path.join(d, '*.json'))):
            try:
                t = json.load(open(p))
                out.append((int(t['seed']), p, t.get('name', '?')))
            except Exception:
                pass
    return out


TAPES = tape_list()
OPP_CLASSES = ['r5', 'tape', 'v48', 'ik', 'pk58']
OPP_FILE = {'r5': 'vF1_r5.py', 'tape': 'tape_agent.py', 'v48': 'v48_agent.py', 'ik': 'v_ik.py', 'pk58': 'v_pk58.py'}
SYN_SEEDS = [1500000 + 10000 * i for i in range(60)]      # 全部 < 2510000(留出块不碰)


def hours_for_day(d):
    """每日取几个小时(h0 + 若干随机): 早期日更密, 抵消「分支日 >= d 才覆盖 d」造成的晚期偏斜。"""
    return 5 if d <= 9 else 3


def build_jobs(n_jobs, mix, seed0=20260906, dmin=3, dmax=26):
    rng = random.Random(seed0)
    classes, weights = zip(*mix)
    dbs = list(range(dmin, dmax + 1))
    dbw = [1.0 / (b - 1) for b in dbs]        # 偏早分支: 早期日的样本才有来源
    jobs = []
    seen = set()
    while len(jobs) < n_jobs:
        cls = rng.choices(classes, weights=weights)[0]
        if cls == 'tape':
            s, tp, nm = TAPES[rng.randrange(len(TAPES))]
            seed, tape = s, tp
        else:
            seed, tape = SYN_SEEDS[rng.randrange(len(SYN_SEEDS))], ''
        vi = rng.randrange(len(VARIANTS))
        db = rng.choices(dbs, weights=dbw)[0]
        key = (cls, seed, vi, db)
        if key in seen:
            continue
        seen.add(key)
        jobs.append((len(jobs), cls, seed, tape, vi, db, rng.randrange(10 ** 9)))
    return jobs


# ---------------------------------------------------------------- worker
_W_STATE = {}


def _init():
    sys.path.insert(0, CPPSIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    import features as F
    _W_STATE['kagsim'] = kagsim
    _W_STATE['GA'] = GA
    _W_STATE['F'] = F


def run_job(job):
    jid, cls, seed, tape, vi, db, rseed = job
    kagsim = _W_STATE['kagsim']; GA = _W_STATE['GA']; F = _W_STATE['F']
    rng = random.Random(rseed)
    vname, vkind, vspec = VARIANTS[vi]
    if cls == 'tape':
        os.environ['TAPE_FILE'] = tape
    b = GA.load_agent(os.path.join(DEV, OPP_FILE[cls]), 'o%d' % jid)
    a = GA.load_agent(os.path.join(DEV, ME), 'm%d' % jid)
    if vkind == 'W':
        a._W = tuple(vspec)
    else:
        a._P.update(vspec)
    g = kagsim.Game(seed)
    t_b = 24 * db
    for t in range(t_b):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    ob0 = g.observe(0)
    oppriv = g.observe(1)['private']
    shops = list((ob0.get('town') or {}).get('unlocked_shops') or [])
    kagsim.set_shop_schedule(shops)
    g2 = kagsim.Game(seed)
    g2.set_state(ob0, 0, seed, oppriv)
    kagsim.set_shop_schedule([])
    a2 = GA.load_agent(os.path.join(DEV, ME), 'c%d' % jid)      # 基线, _W=() —— 与规划器 rollout 同口径

    want = {}
    for d in range(max(3, db), 28):
        hrs = [0] + sorted(rng.sample(range(1, 24), hours_for_day(d) - 1))
        for h in hrs:
            st = d * 24 + h
            if t_b <= st < N_STEPS:
                want[st] = (d, h)
    X = np.zeros((len(want), F.NF), dtype=np.float32)
    mm = np.zeros(len(want), dtype=np.float64)
    mo = np.zeros(len(want), dtype=np.float64)
    dd = np.zeros(len(want), dtype=np.int16)
    hh = np.zeros(len(want), dtype=np.int16)
    ag = np.zeros(len(want), dtype=np.int16)
    n = 0
    for t in range(t_b, N_STEPS):
        ob = g2.observe(0)
        if t in want:
            F.phi(ob, out=X[n])
            mm[n] = ob['farms'][0]['money']; mo[n] = ob['farms'][1]['money']
            dd[n], hh[n] = want[t]
            ag[n] = t - t_b
            n += 1
        g2.step(a2.agent(ob), b.agent(g2.observe(1)))
    fin = g2.observe(0)['farms']
    fm, fo = float(fin[0]['money']), float(fin[1]['money'])
    return dict(X=X[:n], y_me=(fm - mm[:n]).astype(np.float32), y_opp=(fo - mo[:n]).astype(np.float32),
                money_me=mm[:n].astype(np.float32), money_opp=mo[:n].astype(np.float32),
                day=dd[:n], hour=hh[:n], age=ag[:n],
                opp=np.full(n, OPP_CLASSES.index(cls), dtype=np.int8),
                seed=np.full(n, seed, dtype=np.int64),
                variant=np.full(n, vi, dtype=np.int8),
                branch=np.full(n, db, dtype=np.int16),
                final_me=np.full(n, fm, dtype=np.float32), final_opp=np.full(n, fo, dtype=np.float32))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=200)
    ap.add_argument('--procs', type=int, default=4)
    ap.add_argument('--out', default='v1')
    ap.add_argument('--seed0', type=int, default=20260906)
    ap.add_argument('--mix', default='r5:25,tape:30,v48:15,ik:15,pk58:15')
    ap.add_argument('--dmin', type=int, default=3)
    ap.add_argument('--dmax', type=int, default=26)
    args = ap.parse_args()
    mix = [(k, float(v)) for k, v in (x.split(':') for x in args.mix.split(','))]
    jobs = build_jobs(args.jobs, mix, args.seed0, args.dmin, args.dmax)
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    parts = []
    done = 0
    with mp.Pool(args.procs, initializer=_init) as p:
        for r in p.imap_unordered(run_job, jobs, chunksize=1):
            parts.append(r); done += 1
            if done % 25 == 0:
                el = time.time() - t0
                print('  %d/%d jobs  %d rows  %.0fs  eta %.0fs' % (done, len(jobs), sum(len(x['day']) for x in parts), el, el / done * (len(jobs) - done)), flush=True)
    keys = list(parts[0].keys())
    out = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    path = os.path.join(OUT_DIR, 'vdata_%s.npz' % args.out)
    np.savez_compressed(path, **out)
    print('wrote %s  rows=%d  feats=%d  %.0fs' % (path, len(out['day']), out['X'].shape[1], time.time() - t0))
    import collections
    print('by opp:', {OPP_CLASSES[k]: int(v) for k, v in zip(*np.unique(out['opp'], return_counts=True))})
    print('towns:', len(np.unique(out['seed'])), ' variants:', len(np.unique(out['variant'])))
    print('day hist:', dict(collections.Counter(out['day'].tolist())))


if __name__ == '__main__':
    main()
