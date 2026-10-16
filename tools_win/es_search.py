# 执行器打分器的进化搜索(0905, USER:「该用 RL 解决」+「先把搜索方案穷尽,不要有纰漏」)
# 搜的对象 = 派工器给 (单位, 任务) 打分时的 8 个特征权重 _W(不是阈值、不是计划表)。
#   特征: [同格连做, 距离0, 距离1, 距离/8, 任务价值/1200, 是否畜牧类, 是否水肥类, 小时/23]
#   打分 = 原式 × ∏(1 + w_i · f_i);  _W 全 0 => 与原 agent 逐位相同(已验 24/24 + 2880/2880)
# 方法 = CEM(交叉熵): 高斯采样 -> 评估 -> 取精英 -> 更新均值与方差; 回报 = 双侧钱差(不是自家钱)
# 判据(承接 SEARCH_PLAN 的全部防线): 期望得分(平局 0.5) · 公开家族防崩盘地板 · 自身收入不降 · 留出块中检
# 用法: python es_search.py TAG [--gens 12] [--pop 16] [--elite 5] [--seeds 8] [--base vN16a.py]
import os, sys, json, re, random, statistics, collections
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'; os.makedirs(OUT, exist_ok=True)
TRAIN_OPPS = ['v_pk58.py', 'v48_agent.py', 'vF1_r5.py']            # 训练对手(强池)
GUARD_OPPS = ['v48_agent.py', 'vF1_r5.py', 'v_pk58.py', 'v_ik.py', 'v_hfx.py']
NW = 8
LO, HI = -0.9, 3.0


def materialize(name, base, w):
    src = open(os.path.join(DEV, base), encoding='utf-8').read()
    m = re.search(r'^_W = \(\)$', src, flags=re.M); assert m, 'no _W hook'
    src = src.replace(m.group(0), '_W = ' + repr(tuple(round(float(x), 4) for x in w)))
    open(os.path.join(DEV, '_%s.py' % name), 'w', encoding='utf-8').write(src)
    return '_%s.py' % name


def job(t):
    c, o, s, seat = t
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        me, op = GA.play(os.path.join(DEV, c), os.path.join(DEV, o), s, seat)
        return t, me, op
    except Exception:
        return t, 0.0, 0.0


def run(pool, cands, opps, seeds):
    jobs = [(c, o, s, seat) for c in cands for o in opps for s in seeds for seat in (0, 1)]
    res = pool.map(job, jobs, chunksize=2)
    agg = {}; per_seed = {}
    for (c, o, s, seat), me, op in res:
        a = agg.setdefault(c, {}); b = a.setdefault(o, [0.0, 0, 0.0, 0.0])
        b[0] += 1.0 if me > op else (0.5 if me == op else 0.0); b[1] += 1; b[2] += me - op; b[3] += me
        per_seed.setdefault(c, {}).setdefault((o, s), []).append(me - op)
    out = {}
    for c, per in agg.items():
        sc = {o: 100.0 * v[0] / v[1] for o, v in per.items()}
        _ps = [sum(vv) / len(vv) for vv in per_seed.get(c, {}).values()]   # 每(对手,种子)双席平均 = 一个配对观测
        _se = (statistics.pstdev(_ps) / max(1, len(_ps) - 1) ** 0.5) if len(_ps) > 1 else float('nan')
        out[c] = {'per': sc, 'mean': sum(sc.values()) / len(sc), 'min': min(sc.values()),
                  'diff': sum(v[2] for v in per.values()) / sum(v[1] for v in per.values()),
                  'rev': sum(v[3] for v in per.values()) / sum(v[1] for v in per.values()),
                  'se': _se, 'n_pairs': len(_ps)}
    return out


def main():
    tag = sys.argv[1]; arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    gens, pop, elite, nseeds = int(arg('--gens', 12)), int(arg('--pop', 16)), int(arg('--elite', 5)), int(arg('--seeds', 8))
    base = arg('--base', 'vN16a.py')
    seeds = [1510000 + 10000 * i for i in range(nseeds)]
    hold = [2510000 + 10000 * i for i in range(8)]
    rng = random.Random(20260905)
    mu = [0.0] * NW; sd = [0.45] * NW
    log = []; best = None
    with mp.Pool(int(os.environ.get('ES_PROCS', '10'))) as pool:
        r0 = run(pool, [base], TRAIN_OPPS, seeds); g0 = run(pool, [base], GUARD_OPPS, hold)
        b_mean, b_diff, b_rev = r0[base]['mean'], r0[base]['diff'], r0[base]['rev']
        print('基线 %s: 得分 %.1f%% 钱差 %+.0f 自身钱 %.0f | 逐族 %s' % (base, b_mean, b_diff, b_rev, {k[:5]: round(v) for k, v in r0[base]['per'].items()}), flush=True)
        print('基线地板(留出块 5 族): %s' % {k[:4]: round(v) for k, v in g0[base]['per'].items()}, flush=True)
        best = (b_mean, b_diff, [0.0] * NW)
        for g in range(gens):
            cands = []
            for i in range(pop):
                w = [min(HI, max(LO, rng.gauss(mu[j], sd[j]))) for j in range(NW)]
                cands.append((materialize('%s_g%d_%02d' % (tag, g, i), base, w), w))
            r = run(pool, [c[0] for c in cands], TRAIN_OPPS, seeds)
            ranked = sorted(cands, key=lambda c: -(r[c[0]]['diff']))     # 回报 = 双侧钱差
            el = [c[1] for c in ranked[:elite]]
            for j in range(NW):
                vals = [e[j] for e in el]
                mu[j] = statistics.mean(vals); sd[j] = max(0.08, statistics.pstdev(vals) if len(vals) > 1 else sd[j] * 0.8)
            top = ranked[0]; m = r[top[0]]
            _ds = sorted((r[c[0]]['diff'] for c in cands), reverse=True)
            _spread = _ds[0] - _ds[min(elite, len(_ds) - 1)]      # 实际在筛的差值 = 第1名 vs 精英边界
            _noise = 1.766 * m['se']                              # 16 抽取最大的期望上偏
            line = 'gen %2d: 最好 得分 %.1f%% 钱差 %+7.0f 自身钱 %.0f | SE %.0f (n=%d 配对) 筛的差值 %.0f 噪声上偏 %.0f%s | mu %s' % (
                g, m['mean'], m['diff'], m['rev'], m['se'], m['n_pairs'], _spread, _noise,
                '  <<< 差值 < 噪声, 本代排序无信息' if _spread < _noise else '', [round(x, 2) for x in mu])
            print(line, flush=True); log.append(line)
            if m['diff'] > best[1]:
                gg = run(pool, [top[0]], GUARD_OPPS, hold)
                floor_ok = all(gg[top[0]]['per'][o] >= g0[base]['per'][o] - 8.0 for o in GUARD_OPPS)
                rev_ok = m['rev'] >= b_rev * 0.98
                if floor_ok and rev_ok:
                    best = (m['mean'], m['diff'], top[1]); print('   采纳: 地板 %s' % {k[:4]: round(v) for k, v in gg[top[0]]['per'].items()}, flush=True)
                else:
                    print('   驳回: %s' % ('地板塌陷 ' + str({k[:4]: round(gg[top[0]]['per'][k] - g0[base]['per'][k]) for k in GUARD_OPPS}) if not floor_ok else '自身钱 %.0f < 基线 98%%' % m['rev']), flush=True)
        if best[2] and any(abs(x) > 1e-9 for x in best[2]):
            fn = materialize(tag + '_best', base, best[2])
            hr = run(pool, [base, fn], GUARD_OPPS, hold)
            print('最优 _W = %s' % [round(x, 3) for x in best[2]], flush=True)
            print('留出块 5 族: 基线 %s -> 最优 %s' % ({k[:4]: round(v) for k, v in hr[base]['per'].items()}, {k[:4]: round(v) for k, v in hr[fn]['per'].items()}), flush=True)
            json.dump({'W': best[2], 'train_mean': best[0], 'train_diff': best[1]}, open(os.path.join(OUT, 'es_%s.json' % tag), 'w'))
    open(os.path.join(OUT, 'es_%s.log' % tag), 'w').write('\n'.join(log))


if __name__ == '__main__':
    main()
