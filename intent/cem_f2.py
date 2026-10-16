# 因子 ② 的 CEM 联合优化。协议见 intent/PREREG_0909.md(开跑前写死)。
#   适应度 = 46 局搜索集(ourband x 双席)上对 vN22a 的【配对钱差】, 共同随机数
#   留出   = 22 局(非 r5 新池 x 双席), 搜索期间不看
#   机制闸 = 件/次收获 必须从 2.39 抬高(钱赢但机制没动 => 不是因子 ②)
#   并行   = 按【候选 x 局】铺满全核(无尾巴), 状态可续跑
#   用法: python cem_f2.py [gens=8] [pop=24] [elite=6] [procs=12] [tag=f2_0909]
import os, sys, json, time, math, random
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
OUT = '/home/mio/kaggriculture/f2run'

# (键, 类型, 低, 高, 初值) —— 全部属于因子 ②, 不含任何改变动作数量的旋钮
DIMS = [
    ('wheat_yu_cut',      'i', 2, 6, 3),
    ('wheat_harvest_mode', 'i', 0, 1, 0),
    ('melon_harvest_age', 'i', 9, 12, 10),
    ('harv_full_k',       'f', 0.4, 1.6, 0.9),
    ('harv_part_k',       'f', 0.0, 1.0, 0.5),
    ('straw_cap_harvest', 'i', 0, 1, 0),
    ('wheat_fert_from',   'i', 0, 20, 10),
    ('fert_melon_from',   'i', 0, 20, 0),
    ('straw_fert_mode',   'i', 0, 3, 1),
    ('fert_buy_mode',     'i', 0, 1, 1),
    ('fert_buy_px',       'f', 25.0, 140.0, 60.88443756706483),
    ('wheat_fert_k',      'f', 0.3, 3.0, 1.0),
    ('straw_fert_val_k',  'f', 0.3, 2.5, 1.0),
    ('wheat_water_k',     'f', 0.5, 5.0, 2.0),
    ('water_idle_k',      'f', 0.0, 1.0, 0.1),
    ('water_dying_k',     'f', 1.0, 12.0, 6.0),
]


def games():
    # ⛔ 0909 冒烟发现: ourband 上基线 +5,217(我们赢), 新池上 −13,841(我们输)。
    #    按池切 = 在赢的那一档搜索、拿输的那一档留出, 违反分辨力档规则。改【两池各对半】分层。
    A = sorted(__import__('glob').glob(OURBAND + '/*.json'))
    B = [f for f in sorted(__import__('glob').glob(NEWPOOL + '/*.json'))
         if '765581' not in os.path.basename(f)]
    allg = [(f, s) for f in A for s in (0, 1)] + [(f, s) for f in B for s in (0, 1)]
    search = [g for i, g in enumerate(allg) if i % 2 == 0]
    hold = [g for i, g in enumerate(allg) if i % 2 == 1]
    return search, hold


def clip(v, t, lo, hi):
    v = max(lo, min(hi, v))
    return int(round(v)) if t == 'i' else float(v)


def vec2p(x):
    return {k: clip(x[i], t, lo, hi) for i, (k, t, lo, hi, _) in enumerate(DIMS)}


def _w(args):
    """跑一局, 返回 (钱差, 收获次数, 卖出件数)。"""
    pdict, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22a.py', 'c')
    for k, v in (pdict or {}).items():
        a._P[k] = v
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    nh = 0
    sold = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0) if seat == 0 else a.agent(o1)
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
    return (me - op, nh, sold)


if __name__ == '__main__':
    from multiprocessing import Pool
    gens = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    pop = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    elite = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    procs = int(sys.argv[4]) if len(sys.argv) > 4 else 12
    tag = sys.argv[5] if len(sys.argv) > 5 else 'f2_0909'
    os.makedirs(OUT, exist_ok=True)
    S, H = games()
    print('搜索集 %d 局 / 留出集 %d 局(搜索期间不看)。pop=%d elite=%d gens=%d' % (len(S), len(H), pop, elite, gens), flush=True)

    # 基线(共同随机数): vN22a 在两个集合上的逐局结果, 只算一次
    st = OUT + '/%s_state.json' % tag
    P = Pool(procs)
    t0 = time.time()
    base = {}
    for nm, G in (('S', S), ('H', H)):
        r = P.map(_w, [({}, tp, s) for tp, s in G])
        base[nm] = np.array([x[0] for x in r], dtype=np.float64)
        nh = float(np.mean([x[1] for x in r])); sd = float(np.mean([x[2] for x in r]))
        print('基线 %s: 钱差均 %+.0f, 收获 %.0f 次, 卖(不含肥) %.0f 件 => **%.2f 件/次收获**'
              % (nm, base[nm].mean(), nh, sd, sd / max(1, nh)), flush=True)
    # ⛔ 门槛必须用【配对差】的 SD, 不是基线绝对钱差的 SD(共同随机数下配对差方差小得多)。
    #    用一个已知非恒等的探针候选实测一次典型配对 SD。
    probe = dict((k, v) for k, v in vec2p([d[4] for d in DIMS]).items())
    probe['wheat_yu_cut'] = 5
    rp = P.map(_w, [(probe, tp, s) for tp, s in S])
    dp = np.array([x[0] for x in rp], dtype=np.float64) - base['S']
    SE_S = dp.std(ddof=1) / math.sqrt(len(S))
    GATE = 2.8 * SE_S
    print('探针(wheat_yu_cut=5) 配对差 %+.0f ± %.0f -> 搜索集门槛 2.8xSE = %.0f' % (dp.mean(), SE_S, GATE), flush=True)
    print('留出集只作否决;全 68 局 MDE=4372  [%.0fs]' % (time.time() - t0), flush=True)

    if os.path.exists(st):
        z = json.load(open(st)); mu = np.array(z['mu']); sd_ = np.array(z['sd']); g0 = z['gen']
        print('续跑: 从第 %d 代继续' % g0, flush=True)
    else:
        mu = np.array([d[4] for d in DIMS], dtype=np.float64)
        sd_ = np.array([(d[3] - d[2]) * 0.30 for d in DIMS], dtype=np.float64)
        g0 = 0
    rng = np.random.default_rng(20260909)
    log = open(OUT + '/%s.jsonl' % tag, 'a')
    best_ever = None
    for gen in range(g0, g0 + gens):
        X = [mu.copy()] + [mu + sd_ * rng.standard_normal(len(DIMS)) for _ in range(pop - 1)]
        Ps = [vec2p(x) for x in X]
        jobs = [(Ps[i], tp, s) for i in range(pop) for tp, s in S]
        tg = time.time()
        out = P.map(_w, jobs)
        n = len(S)
        fit = np.zeros(pop); yph = np.zeros(pop); tstat = np.zeros(pop)
        for i in range(pop):
            seg = out[i * n:(i + 1) * n]
            d = np.array([x[0] for x in seg], dtype=np.float64) - base['S']
            fit[i] = d.mean()
            tstat[i] = d.mean() / max(1e-9, d.std(ddof=1) / math.sqrt(len(d)))
            h = float(np.mean([x[1] for x in seg])); sdd = float(np.mean([x[2] for x in seg]))
            yph[i] = sdd / max(1, h)
        order = np.argsort(-fit)
        el = order[:elite]
        mu = np.mean([X[i] for i in el], axis=0)
        sd_ = np.std([X[i] for i in el], axis=0) + 0.02 * np.array([(d[3] - d[2]) for d in DIMS])
        b = int(order[0])
        rec = {'gen': gen, 'best': float(fit[b]), 'mean_elite': float(fit[el].mean()),
               'yph_best': float(yph[b]), 'p_best': Ps[b]}
        log.write(json.dumps(rec) + '\n'); log.flush()
        print('gen %2d  best %+8.0f (t=%.2f)  elite均 %+8.0f  件/次收获 %.2f  [%.0fs]  %s'
              % (gen, fit[b], tstat[b], fit[el].mean(), yph[b],
                 time.time() - tg,
                 ' '.join('%s=%s' % (k, Ps[b][k]) for k in ('wheat_yu_cut', 'harv_part_k', 'melon_harvest_age', 'fert_buy_px')
                          if k in Ps[b])), flush=True)
        if best_ever is None or fit[b] > best_ever[0]:
            best_ever = (float(fit[b]), Ps[b], float(yph[b]))
            json.dump({'fit_search': best_ever[0], 'yph': best_ever[2], 'p': best_ever[1]},
                      open(OUT + '/%s_best.json' % tag, 'w'), indent=1)
        json.dump({'mu': list(mu), 'sd': list(sd_), 'gen': gen + 1}, open(st, 'w'))

    # 留出集 + 全 68 局: 只对最优候选跑一次
    print()
    print('=== 留出验收(搜索期间一次没看过) ===', flush=True)
    bp = best_ever[1]
    rh = P.map(_w, [(bp, tp, s) for tp, s in H])
    dh = np.array([x[0] for x in rh], dtype=np.float64) - base['H']
    seh = dh.std(ddof=1) / math.sqrt(len(H))
    dall = np.concatenate([np.array([0.0])])  # 占位
    rs = P.map(_w, [(bp, tp, s) for tp, s in S])
    ds = np.array([x[0] for x in rs], dtype=np.float64) - base['S']
    dfull = np.concatenate([ds, dh]); sef = dfull.std(ddof=1) / math.sqrt(len(dfull))
    nh = float(np.mean([x[1] for x in rs + rh])); sd2 = float(np.mean([x[2] for x in rs + rh]))
    print('最优候选:')
    ses = ds.std(ddof=1) / math.sqrt(len(S))
    print('  搜索集 %d 局  %+8.0f ± %-6.0f  (门槛 2.8xSE=%.0f)  %s'
          % (len(S), ds.mean(), ses, 2.8 * ses, '过' if ds.mean() > 2.8 * ses else '**不过**'))
    print('  留出集 22 局  %+8.0f ± %-6.0f  (只作否决)     %s' % (dh.mean(), seh, '过' if dh.mean() > 0 else '**否决**'))
    print('  全 68 局      %+8.0f ± %-6.0f  (MDE 4372)     %s' % (dfull.mean(), sef, '过闸' if dfull.mean() > 4372 else '**未过 MDE**'))
    print('  机制: 件/次收获 %.2f (基线 2.39, 顶尖 3.61)  %s' % (sd2 / max(1, nh), '机制动了' if sd2 / max(1, nh) > 2.45 else '**机制没动 => 不是因子②**'))
    print('  参数:', json.dumps(bp, ensure_ascii=False))
    P.close()
