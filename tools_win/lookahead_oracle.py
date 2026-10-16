# 叠加实验(0905): 单步增益能不能叠加? 在 60 个决策点上, 每次用全程 rollout 选最优替代并真的执行, 终局比基线多多少。
#   gain_realized vs sum(单步 gain at chosen points) => 叠加系数。 系数接近 1 => 视野/蒸馏方向成立; 接近 0 => 互相干扰, 关。
# 对手 = r5 固定带(精确)。全部在训练块。
# 用法: python lookahead_oracle.py [--towns 3] [--every 12] [--procs 12] [--base vN18a.py]
import os, sys, json, random, time, collections
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'; TRAIN0 = 1510000
BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else 'vN18a.py'


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def record_opp(seed):
    import kagsim; kagsim.set_fixed_shops(True)
    a = GA.load_agent(os.path.join(DEV, BASE), 'a'); b = GA.load_agent(os.path.join(DEV, 'vF1_r5.py'), 'b'); g = kagsim.Game(seed)
    t = []
    for _ in range(719):
        A = a.agent(g.observe(0)); B = b.agent(g.observe(1)); t.append(B); g.step(A, B)
    return t


_G = {}


def _init(opp_tape):
    import kagsim; kagsim.set_fixed_shops(True)
    _G['opp'] = opp_tape; _G['K'] = kagsim


def rollout(job):
    """(seed, overrides{T:(w,nm)}, T, cand(w,nm)) -> 终局钱差。前缀按已提交的 overrides 复现, T 用 cand, 之后贪心。"""
    seed, overrides, T, cand = job
    K = _G['K']; opp = _G['opp']
    m = GA.load_agent(os.path.join(DEV, BASE), 'o%s_%d' % (T, random.randrange(10 ** 9)))
    g = K.Game(seed)
    for t in range(719):
        o = g.observe(0)
        ov = overrides.get(t)
        if t == T: ov = cand
        if ov is not None:
            w, nm = ov
            if w is not None: m._W = tuple(w)
            A = m.agent(o); m._W = ()
            if nm: A = dict(A); A['market'] = []
        else:
            A = m.agent(o)
        g.step(A, opp[t])
    f = g.observe(0)['farms']
    return job, f[0]['money'] - f[1]['money']


def main():
    ntowns = int(arg('--towns', 3)); every = int(arg('--every', 12)); procs = int(arg('--procs', 12))
    seeds = [TRAIN0 + 10000 * i for i in range(ntowns)]
    rng = random.Random(20260905)
    W = [tuple(round(rng.uniform(-0.6, 1.5), 3) for _ in range(8)) for _ in range(5)]
    cands = [(None, False)] + [(w, False) for w in W] + [(None, True)]      # 第一个 = 贪心本身
    Ts = list(range(6, 719, every))
    opp_tape = record_opp(seeds[0])
    t0 = time.time()
    with mp.Pool(procs, initializer=_init, initargs=(opp_tape,)) as pool:
        base = {s: v for (s, _, _, _), v in pool.map(rollout, [(s, {}, None, None) for s in seeds])}
        print('基线钱差: %s' % {s: round(v) for s, v in base.items()}, flush=True)
        overrides = {s: {} for s in seeds}; cur = dict(base); log = {s: [] for s in seeds}; single_sum = {s: 0.0 for s in seeds}
        for i, T in enumerate(Ts):
            jobs = [(s, overrides[s], T, c) for s in seeds for c in cands]
            res = pool.map(rollout, jobs, chunksize=1)
            byseed = collections.defaultdict(list)
            for (s, _, _, c), v in res: byseed[s].append((v, c))
            for s in seeds:
                greedy_v = next(v for v, c in byseed[s] if c == (None, False))
                best_v, best_c = max(byseed[s], key=lambda x: x[0])
                if best_v > greedy_v + 1e-9 and best_c != (None, False):
                    overrides[s][T] = best_c; single_sum[s] += best_v - greedy_v
                    log[s].append((T, round(best_v - greedy_v), 'nm' if best_c[1] else 'W'))
                cur[s] = best_v
            if (i + 1) % 10 == 0:
                print('  T=%3d (%2d/%d, %.0fs): 当前终局 %s | 已覆写 %s' % (T, i + 1, len(Ts), time.time() - t0, {s: round(cur[s]) for s in seeds}, {s: len(overrides[s]) for s in seeds}), flush=True)
    print()
    print('%-9s %9s %9s %9s %9s %9s %7s' % ('城', '基线', '神谕引导', '实现增益', '单步增益和', '叠加系数', '覆写数'))
    tot_r = tot_s = 0.0
    for s in seeds:
        r = cur[s] - base[s]; tot_r += r; tot_s += single_sum[s]
        print('%-9d %9.0f %9.0f %+9.0f %+9.0f %7.2f %7d' % (s, base[s], cur[s], r, single_sum[s], (r / single_sum[s]) if single_sum[s] else float('nan'), len(overrides[s])))
    print('合计: 实现 %+.0f / 单步和 %+.0f = 叠加系数 %.2f' % (tot_r, tot_s, tot_r / tot_s if tot_s else float('nan')))
    json.dump({'base': base, 'oracle': cur, 'overrides': {str(s): {str(k): str(v) for k, v in o.items()} for s, o in overrides.items()}, 'log': {str(s): l for s, l in log.items()}},
              open(os.path.join(OUT, 'lookahead_oracle.json'), 'w'))
    print('-> %s/lookahead_oracle.json  (用时 %.0fs)' % (OUT, time.time() - t0))


if __name__ == '__main__':
    main()
