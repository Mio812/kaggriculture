# 计划表搜索(0905, USER:「要不 RL 要不搜索, 放弃底座思路, 把知识转换为可发展的」)
# 搜的对象 = 逐日目标向量 _PT[day] = (牛, 羊, 鹅, 雇工, 麦地, 莓地, 瓜地), 不是旋钮阈值。
# 初值 = 0904 从 20 局顶尖回放抽出的日程表; 目标函数 = 尺子口径的「家族最小胜率」(固定店, 双席, 配对种子)。
# 用法: python plan_search.py TAG [--gens 8] [--pop 12] [--elite 4] [--seeds 16] [--base vN15a.py]
import os, sys, json, re, time, random, statistics, copy
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'; os.makedirs(OUT, exist_ok=True)
FAMS = ['v48_agent.py', 'vF1_r5.py', 'v_pk58.py', 'v_ik.py', 'v_hfx.py']
KEYS = ('cow', 'sheep', 'goose', 'hands', 'wheat', 'straw', 'melon')
# 顶尖日程(intel_notes/top_schedule_0904.md, 剔除独占簇后 n=20 席): d3/9/15/21/29 的锚点, 其余线性插值
ANCHOR_TOP = {0: (2, 2, 0, 5, 7, 0, 12), 3: (3, 2, 0, 5, 8, 0, 11), 9: (7, 5, 0, 10, 6, 20, 11),
              15: (8, 8, 1, 11, 23, 34, 1), 21: (8, 8, 1, 12, 23, 33, 1), 29: (7, 8, 1, 11, 7, 0, 0)}
# 我方 vN13a 自身实际计划(4 城 h0 日志均值) —— 搜索从这里出发(顶尖日程直接套进我方执行器 min 0.0%, 已证不可用)
ANCHOR = {0: (3, 3, 1, 7, 5, 34, 15), 3: (3, 8, 2, 7, 5, 34, 15), 6: (3, 8, 2, 9, 5, 34, 15),
          9: (3, 8, 3, 9, 26, 34, 15), 12: (3, 7, 4, 11, 26, 36, 15), 15: (3, 7, 5, 11, 26, 36, 15),
          18: (4, 10, 5, 11, 26, 36, 15), 21: (6, 10, 5, 11, 26, 36, 15), 24: (7, 10, 6, 11, 26, 38, 15),
          27: (7, 10, 6, 11, 26, 38, 15), 29: (7, 10, 6, 11, 26, 38, 15)}
BOUND = {'cow': (0, 12), 'sheep': (0, 14), 'goose': (0, 6), 'hands': (3, 13), 'wheat': (0, 45), 'straw': (0, 48), 'melon': (0, 16)}


def interp(anchor):
    days = sorted(anchor); out = {}
    for d in range(30):
        lo = max([x for x in days if x <= d], default=days[0]); hi = min([x for x in days if x >= d], default=days[-1])
        if lo == hi: out[d] = tuple(int(v) for v in anchor[lo]); continue
        f = (d - lo) / float(hi - lo)
        out[d] = tuple(int(round(anchor[lo][i] + f * (anchor[hi][i] - anchor[lo][i]))) for i in range(7))
    return out


def materialize(name, base, table):
    src = open(os.path.join(DEV, base), encoding='utf-8').read()
    m = re.search(r'^_PT = \{\}$', src, flags=re.M)
    assert m, 'no _PT hook'
    src = src.replace(m.group(0), '_PT = ' + repr({d: list(v) for d, v in table.items()}))
    path = os.path.join(DEV, '_%s.py' % name); open(path, 'w', encoding='utf-8').write(src)
    return '_%s.py' % name


def job(t):
    cand, opp, seed, seat = t
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, opp), seed, seat)
        return cand, opp, seed, seat, me, op
    except Exception:
        return cand, opp, seed, seat, 0.0, 0.0


def evaluate(pool, cands, seeds):
    jobs = [(c, o, s, seat) for c in cands for o in FAMS for s in seeds for seat in (0, 1)]
    res = pool.map(job, jobs, chunksize=2)
    W = {}
    for c, o, s, seat, me, op in res: W.setdefault(c, {}).setdefault(o, []).append(1.0 if me > op else 0.0)
    out = {}
    for c in cands:
        per = {o: 100.0 * sum(W[c][o]) / len(W[c][o]) for o in FAMS}
        out[c] = {'per': per, 'min': min(per.values()), 'mean': sum(per.values()) / len(per)}
    return out


def perturb(table, sigma, rng):
    t = {d: list(v) for d, v in table.items()}
    for d in range(30):
        for i, k in enumerate(KEYS):
            if rng.random() < 0.35:
                lo, hi = BOUND[k]
                t[d][i] = int(min(hi, max(lo, t[d][i] + round(rng.gauss(0, sigma[k])))))
    for d in range(1, 30):   # 单调性: 畜群/雇工不下降(除 d29)
        for i in (0, 1, 2, 3):
            if d < 29: t[d][i] = max(t[d][i], t[d - 1][i])
    return {d: tuple(v) for d, v in t.items()}


def main():
    tag = sys.argv[1]; arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    gens, pop, elite, nseeds = int(arg('--gens', 8)), int(arg('--pop', 12)), int(arg('--elite', 4)), int(arg('--seeds', 16))
    base = arg('--base', 'vN15a.py')
    seeds = [1510000 + 10000 * i for i in range(nseeds)]
    rng = random.Random(20260905)
    cur = interp(ANCHOR)
    sigma = {'cow': 1.0, 'sheep': 1.0, 'goose': 0.6, 'hands': 0.8, 'wheat': 3.0, 'straw': 3.0, 'melon': 1.5}
    log = []
    with mp.Pool(12) as pool:
        b0 = materialize(tag + '_seed', base, cur)
        r0 = evaluate(pool, [base, b0], seeds)
        print('基线 %s: min %.1f%% mean %.1f%% %s' % (base, r0[base]['min'], r0[base]['mean'], {k[:4]: round(v) for k, v in r0[base]['per'].items()}), flush=True)
        print('顶尖日程初值: min %.1f%% mean %.1f%% %s' % (r0[b0]['min'], r0[b0]['mean'], {k[:4]: round(v) for k, v in r0[b0]['per'].items()}), flush=True)
        best = (r0[b0]['min'], r0[b0]['mean'], cur) if r0[b0]['min'] >= r0[base]['min'] else (r0[base]['min'], r0[base]['mean'], None)
        elites = [cur]
        for g in range(gens):
            cands = []
            for i in range(pop):
                src = rng.choice(elites)
                t = perturb(src, sigma, rng)
                cands.append((materialize('%s_g%d_%02d' % (tag, g, i), base, t), t))
            r = evaluate(pool, [c[0] for c in cands], seeds)
            ranked = sorted(cands, key=lambda c: (-r[c[0]]['min'], -r[c[0]]['mean']))
            elites = [c[1] for c in ranked[:elite]]
            top = ranked[0]
            if (r[top[0]]['min'], r[top[0]]['mean']) > (best[0], best[1]): best = (r[top[0]]['min'], r[top[0]]['mean'], top[1])
            line = 'gen %d: best min %.1f%% mean %.1f%% %s | 历史最好 min %.1f%%' % (g, r[top[0]]['min'], r[top[0]]['mean'], {k[:4]: round(v) for k, v in r[top[0]]['per'].items()}, best[0])
            print(line, flush=True); log.append(line)
            for k in sigma: sigma[k] *= 0.85
    if best[2]:
        materialize(tag + '_best', base, best[2])
        json.dump({d: list(v) for d, v in best[2].items()}, open(os.path.join(OUT, 'plan_%s.json' % tag), 'w'))
        print('最优计划表 -> dev/_%s_best.py 与 %s/plan_%s.json' % (tag, OUT, tag))
    open(os.path.join(OUT, 'plan_%s.log' % tag), 'w').write('\n'.join(log))


if __name__ == '__main__':
    main()
