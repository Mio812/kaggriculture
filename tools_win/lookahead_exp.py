# 视野实验(0905, USER:「先做实验」)
# 问题: 每小时贪心决策 vs 全程规划, 差多少钱? 在决策点 T 用别的打分权重产生一个替代动作, 其余步不变, 跑到终局比钱差。
#   gain(T) = max_i V(T, alt_i) - V(greedy)。中位数几十元 => 视野无价值; 几百到几千 => 值得建 lookahead agent。
#   同时记 T+24 的钱差(一天视野代理), 与终局 gain 的相关性决定真 agent 需要多长视野。
# 对手 = r5 的固定带(已验证对我方改动不敏感 => 精确), 对手成本 0。
# 用法: python lookahead_exp.py [--towns 3] [--every 12] [--procs 12] [--base vN18a.py]
import os, sys, json, random, statistics, collections, time
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'
TRAIN0 = 1510000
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


def branch(job):
    """(seed, T, w, nomarket): 第 T 步用权重 w 打分(或去掉市场单), 其余照常; 返回 (终局钱差, T+24 钱差)"""
    seed, T, w, nomarket = job
    K = _G['K']; opp = _G['opp']
    m = GA.load_agent(os.path.join(DEV, BASE), 'b%s_%d' % (T, abs(hash(str(w))) % 10000))
    g = K.Game(seed)
    traj = []
    for t in range(719):
        o = g.observe(0); f = o['farms']; traj.append(f[0]['money'] - f[1]['money'])
        if t == T:
            if w is not None: m._W = tuple(w)
            A = m.agent(o)
            m._W = ()
            if nomarket: A = dict(A); A['market'] = []
        else:
            A = m.agent(o)
        g.step(A, opp[t])
    f = g.observe(0)['farms']; traj.append(f[0]['money'] - f[1]['money'])
    if T is None: return job, traj[-1], traj
    return job, traj[-1], (traj[T + 24] if T + 24 < len(traj) else None, traj[T + 72] if T + 72 < len(traj) else None)


def main():
    ntowns = int(arg('--towns', 3)); every = int(arg('--every', 12)); procs = int(arg('--procs', 12))
    seeds = [TRAIN0 + 10000 * i for i in range(ntowns)]
    rng = random.Random(20260905)
    W = [tuple(round(rng.uniform(-0.6, 1.5), 3) for _ in range(8)) for _ in range(5)]
    alts = [(w, False) for w in W] + [(None, True)]
    Ts = list(range(6, 719, every))
    opp_tape = record_opp(seeds[0])          # r5 开环, 全城同一条带
    jobs = [(s, None, None, False) for s in seeds] + [(s, T, w, nm) for s in seeds for T in Ts for (w, nm) in alts]
    print('分支数 %d (%d 城 × %d 决策点 × %d 替代 + %d 基线)' % (len(jobs), ntowns, len(Ts), len(alts), ntowns), flush=True)
    t0 = time.time()
    with mp.Pool(procs, initializer=_init, initargs=(opp_tape,)) as pool:
        res = pool.map(branch, jobs, chunksize=2)
    print('用时 %.0f s' % (time.time() - t0), flush=True)
    base = {}; btraj = {}; R = collections.defaultdict(dict)
    for (s, T, w, nm), v, extra in res:
        if T is None: base[s] = v; btraj[s] = extra
        else: R[(s, T)][(str(w), nm)] = (v, extra)
    out = {'base': base, 'per_T': {}}
    all_gain = []; all_prox = []; pos = 0; tot = 0; best_kind = collections.Counter(); SEL = {}
    print()
    print('%-9s %9s | %8s %8s %8s %9s' % ('城', '基线钱差', 'T数', '正增益T', '中位max', '合计正增益'))
    for s in seeds:
        gains = []; sum_pos = 0.0; npos = 0
        for T in Ts:
            d = R[(s, T)]
            if not d: continue
            vals = [(v - base[s], (k, pp)) for k, (v, pp) in d.items()]
            mx, (kbest, pbest) = max(vals, key=lambda x: x[0])
            gains.append(mx); all_gain.append(mx)
            if mx > 0: npos += 1; sum_pos += mx; best_kind['nomarket' if kbest[1] else 'W'] += 1
            # 一天视野代理: T+24 的钱差变化 vs 终局变化(同一分支)
            for k, (v, (p24, p72)) in d.items():
                if p24 is not None: all_prox.append(('24', p24 - btraj[s][T + 24], v - base[s]))
                if p72 is not None: all_prox.append(('72', p72 - btraj[s][T + 72], v - base[s]))
            # 按代理选一个替代, 能拿到真增益的几成(操作性判据)
            for hz, idx in (('24', 0), ('72', 1)):
                cand = [(pp[idx] - btraj[s][T + int(hz)], v - base[s]) for k, (v, pp) in d.items() if pp[idx] is not None]
                if cand:
                    pick = max(cand, key=lambda c: c[0])[1]; best = max(c[1] for c in cand)
                    SEL.setdefault(hz, []).append((pick, best))
            out['per_T'].setdefault(str(s), {})[T] = {'max_gain': mx, 'best': str(kbest), 'all': {k[0][:40] + ('|nm' if k[1] else ''): v - base[s] for k, (v, _) in d.items()}}
            tot += 1; pos += (mx > 0)
        print('%-9d %9.0f | %8d %8d %8.0f %9.0f' % (s, base[s], len(gains), npos, statistics.median(gains) if gains else 0, sum_pos))
    print()
    print('全部决策点: %d 个, 其中存在更好替代的 %d 个 (%.0f%%)' % (tot, pos, 100.0 * pos / max(1, tot)))
    print('max 增益分布: 中位 %+.0f | 均值 %+.0f | P75 %+.0f | P90 %+.0f | 最大 %+.0f' % (
        statistics.median(all_gain), statistics.mean(all_gain), sorted(all_gain)[int(0.75 * len(all_gain))], sorted(all_gain)[int(0.9 * len(all_gain))], max(all_gain)))
    print('哪类替代最常最好: %s' % dict(best_kind))
    for hz in ('24', '72'):
        pr = [(a, b) for h, a, b in all_prox if h == hz]
        if len(pr) > 10:
            xs = [a for a, _ in pr]; ys = [b for _, b in pr]
            mx_, my_ = statistics.mean(xs), statistics.mean(ys)
            num = sum((x - mx_) * (y - my_) for x, y in zip(xs, ys)); den = (sum((x - mx_) ** 2 for x in xs) * sum((y - my_) ** 2 for y in ys)) ** 0.5
            sel = SEL.get(hz, [])
            cap = sum(p for p, _ in sel) / max(1e-9, sum(max(0.0, b) for _, b in sel)) if sel else float('nan')
            hit = sum(1 for p, b in sel if b > 0 and p >= 0.5 * b) / max(1, sum(1 for _, b in sel if b > 0))
            print('%s 步视野代理(相对基线同时刻) 与 终局增益 的相关 r = %.3f (n=%d) | 按该代理选替代: 拿到真增益的 %.0f%%, 命中≥一半的决策点 %.0f%%' % (
                hz, num / den if den else float('nan'), len(xs), 100 * cap, 100 * hit))
    json.dump(out, open(os.path.join(OUT, 'lookahead_exp.json'), 'w'), default=str)
    print('-> %s/lookahead_exp.json' % OUT)


if __name__ == '__main__':
    main()
