# 在线规划原型 v2(0905): 在 v1 上各改一处
#   --cands W|P    候选生成器: W = vN 的 _W 打分权重随机重加权(v1); P = 计划层旋钮扰动(畜群/土地/作物上限/跑仓时刻)
#   --opp oracle|online  对手模型: oracle = 先跑活体局录下的未来市场单(v1, 上界); online = 从观测反推过去净供给并外推(在线可得)
# 与 r5 无关: 对手 pk58, 训练城 1510000..。判据: 活体局终局钱差 vs 纯 vN18a。
import os, sys, json, copy, random, time, collections
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; TRAIN0 = 1510000
ME = sys.argv[sys.argv.index('--me') + 1] if '--me' in sys.argv else 'vN18c.py'   # vN18c = vN18a 逐位相同的 3x 快版
OPP = sys.argv[sys.argv.index('--opp-agent') + 1] if '--opp-agent' in sys.argv else 'v_pk58.py'
TOWN0 = int(sys.argv[sys.argv.index('--town0') + 1]) if '--town0' in sys.argv else 0
REAL_SHOPS = '--real-shops' in sys.argv   # 诚实条件: 活体局用 seed 的真实开店抽签, rollout 不知道未来开店(seed_hint 用假种子)
ITEMS = ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL','FERTILIZER')
FAT = {'shed': {k: 1000 for k in ITEMS}, 'seeds': {}, 'inventories': []}
MASK = {'BAKERY': ('EGG','WHEAT'), 'BRUNCH_SPOT': ('EGG','WHEAT','STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT','CARROT','TOMATO','STRAWBERRY'),
        'ICE_CREAM_SHOP': ('STRAWBERRY','MILK','WHEAT'), 'PET_CAFE': ('CARROT',), 'PIZZA_SHOP': ('MILK','TOMATO','WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY','MILK'), 'YARN_STORE': ('WOOL',)}
MULT = {'PET_CAFE': 2, 'YARN_STORE': 2}


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def live_plain(seed):
    import kagsim; kagsim.set_fixed_shops(not REAL_SHOPS)
    a = GA.load_agent(os.path.join(DEV, ME), 'a'); b = GA.load_agent(os.path.join(DEV, OPP), 'b'); g = kagsim.Game(seed)
    opp_mkt = []
    for t in range(719):
        A = a.agent(g.observe(0)); B = b.agent(g.observe(1)); opp_mkt.append(B.get('market') or []); g.step(A, B)
    f = g.observe(0)['farms']
    global _PLAIN_TELE; _PLAIN_TELE = (g.telemetry(0), g.telemetry(1))
    return f[0]['money'], f[1]['money'], opp_mkt


def perturb_P(P, rng):
    """计划层扰动: 每次改 2-4 个旋钮"""
    P = dict(P)
    ks = rng.sample(['straw_cap', 'cap_cow', 'cap_sheep', 'wheat_cap', 'drop_eve_h', 'straw_end_day', 'melon_cap', 'hands_mid', 'hands_late', 'straw_start', 'plant_last_straw'], rng.randint(2, 4))
    for k in ks:
        v = P.get(k)
        if k == 'drop_eve_h': P[k] = rng.choice([18, 20, 22, 99])
        elif isinstance(v, (int, float)):
            f = rng.choice([0.7, 0.85, 1.15, 1.3])
            P[k] = int(round(v * f)) if isinstance(v, int) else v * f
    return P


_PRIOR_CACHE = {}
def _load_prior():
    if not _PRIOR_CACHE: _PRIOR_CACHE.update(json.load(open('/mnt/d/kaggle/data/analysis/opp_daily_prior.json')))
    return _PRIOR_CACHE

def infer_opp_stream(obs_hist, my_orders, t_now, days_ahead):
    """从连续观测反推对手过去净供给(Δ库存 + 排水 − 我方成交), 外推为未来每天的净供给, 摊到 24 步的 SELL/BUY 单"""
    daily = collections.defaultdict(lambda: collections.Counter())   # day -> item -> net
    for t in range(t_now - 1):
        o, o2 = obs_hist[t], obs_hist[t + 1]
        inv1, inv2, pr = o['market']['inventory'], o2['market']['inventory'], o['market']['prices']
        shops = list((o.get('town') or {}).get('unlocked_shops') or [])
        for it in ITEMS:
            drain = (sum(MULT.get(s, 1) for s in shops if it in MASK.get(s, ())) if t % 4 == 0 else 0) + (1 if (t % 24 == 0 and it != 'FERTILIZER') else 0)
            mine = 0
            for od in my_orders[t]:
                if isinstance(od, (list, tuple)) and len(od) > 2 and str(od[1]) == it:
                    q = od[2] if isinstance(od[2], (int, float)) else 0
                    if str(od[0]).upper() == 'SELL': mine += q
                    elif str(od[0]).upper() == 'BUY_PRODUCT': mine -= q
            if float(pr.get(it, 0)) <= 1.0: mine = min(mine, 0)
            daily[t // 24][it] += (float(inv2.get(it, 0)) - float(inv1.get(it, 0))) + drain - mine
    d_now = t_now // 24
    PRIOR = _load_prior()
    level = {}
    for it in ITEMS:
        pri_sofar = sum(PRIOR[it][d] for d in range(d_now)); obs_sofar = sum(daily[d][it] for d in daily if d < d_now)
        level[it] = min(2.5, max(0.4, obs_sofar / pri_sofar)) if pri_sofar > 12 else 1.0     # 先验累计够大才用观测缩放
    stream = []; acc = {it: 0.0 for it in ITEMS}
    for t in range(t_now, 719):
        orders = []; d = t // 24
        for it in ITEMS:
            acc[it] += PRIOR[it][min(29, d)] * level[it] / 24.0
            if acc[it] >= 1.0: q = int(acc[it]); acc[it] -= q; orders.append(['SELL', it, q])
            elif acc[it] <= -1.0 and it in ('WHEAT', 'FERTILIZER'): q = int(-acc[it]); acc[it] += q; orders.append(['BUY_PRODUCT', it, q])
        stream.append(orders)
    return stream


HORIZON = 0
_PLAIN_TELE = None

TV = 0
_INTERVAL = {'GOOSE': (1, 'EGG'), 'COW': (2, 'MILK'), 'SHEEP': (3, 'WOOL')}
def _terminal_value(ob):
    # 截断视野的终值代理(折 0.6): 仓+背货现价 + 牲畜剩余产出 + 作物待收。防止视野边界清算。
    pr = (ob.get('market') or {}).get('prices') or {}; day = ob['day']; priv = ob.get('private') or {}
    v = 0.0
    for it, q in (priv.get('shed') or {}).items():
        if it in pr: v += q * float(pr[it])
    for inv in (priv.get('inventories') or []):
        for it, q in inv.items():
            if it in pr: v += q * float(pr[it])
    for row in ob['farms'][0]['tiles']:
        for t in row:
            if not isinstance(t, dict): continue
            if t.get('animal') in _INTERVAL:
                iv, prod = _INTERVAL[t['animal']]; rem = max(0, (29 - day) // iv)
                v += rem * 2.0 * float(pr.get(prod, 0)) * 0.6 + t.get('yield_units', 0) * float(pr.get(prod, 0))
            elif t.get('kind') == 'PLANT':
                crop = t.get('crop'); age = day - t.get('planted_day', day); yu = t.get('yield_units', 0)
                if crop == 'STRAWBERRY': rem = sum(1 for a in (9, 11, 13, 15) if a > age); v += (yu + rem * 3.0) * float(pr.get(crop, 0)) * 0.6
                elif crop in pr: v += max(yu, 3.0) * float(pr.get(crop, 0)) * 0.6
    return v


# ---- TV=3: 学习型终值(vlab/vmodel.py)。只用我方头 v_me ————————————————
#   ⚠ shift probe: rollout 冻结对手农场(FAT 仓 + PASS 单位 + 模型市场流), 该扰动下 opp 头崩
#     (块置换 MAE +11,038 vs 我方 +310) ⇒ 对手侧一律沿用 tv=1 的做法(otv=0)。
VLAB = '/mnt/d/kaggle/kaggriculture/vlab'
_V = None; _V_OK = None; _V_WARN = [0]
def _vload():
    """整个进程只载一次(fork 前在 main 里预载, 子进程走 copy-on-write)。失败一次就永久退回 tv1 代理。"""
    global _V, _V_OK
    if _V_OK is not None: return _V
    try:
        if VLAB not in sys.path: sys.path.insert(0, VLAB)
        import vmodel
        _V = vmodel.load(); _V_OK = True
    except Exception:
        import traceback
        _V = None; _V_OK = False
        sys.stderr.write('[proto] V 模型不可用, 退回 tv1 代理\n'); traceback.print_exc(file=sys.stderr)
    return _V


def _learned_terminal_value(ob):
    V = _vload()
    if V is not None:
        try: return float(V.predict(ob, 0)[0])
        except Exception:
            import traceback
            if not _V_WARN[0]:
                _V_WARN[0] = 1
                sys.stderr.write('[proto] V.predict 失败, 退回 tv1 代理\n'); traceback.print_exc(file=sys.stderr)
    return _terminal_value(ob)
EVERY = 24
OBJ = "own"
STAGE2 = 0
SCEN = 1

def _opp_terminal_value(ob, opp_stream, t_from, t0, level):
    # 代理对手的终值: 截断后它按模型流还会卖出的量, 按现价折 0.6 计入(与我方终值同口径)
    pr = (ob.get('market') or {}).get('prices') or {}; v = 0.0
    for t in range(t_from, 719):
        mk = opp_stream[t - t0] if mode_online_stream(opp_stream) else opp_stream[t]
        for od in mk:
            if isinstance(od, (list, tuple)) and len(od) > 2 and str(od[0]).upper() == 'SELL' and str(od[1]) in pr and isinstance(od[2], (int, float)):
                v += od[2] * level * float(pr[str(od[1])]) * 0.6
    return v

def rollout_candidate(seed, obs0, t0, cand, opp_stream, shops, mode, tail_acts=None, want_all=False, scen_seed=None, level=1.0):
    import kagsim
    kagsim.set_shop_schedule(shops)
    g = kagsim.Game(seed); g.set_state(obs0, 0, scen_seed if scen_seed is not None else (seed + 7919 if REAL_SHOPS else seed), FAT)   # scen_seed: 未开店抽签的场景; real-shops 下绝不把真 seed 交给 rollout
    kagsim.set_shop_schedule([])
    m = GA.load_agent(os.path.join(DEV, ME), 'c%d' % random.randrange(10 ** 9))
    if mode in ('W', 'W1', 'W2'): m._W = tuple(cand) if cand else ()
    else:
        if cand: m._P.update(cand)
    day_acts = []; all_acts = []
    t_end = 719 if HORIZON <= 0 else min(719, t0 + HORIZON)
    for t in range(t0, t_end):
        if tail_acts is not None and t >= t0 + EVERY: A = tail_acts[t - t0]
        else: A = m.agent(g.observe(0))
        if t < t0 + EVERY: day_acts.append(A)
        if want_all: all_acts.append(A)
        mk = opp_stream[t - t0] if mode_online_stream(opp_stream) else opp_stream[t]
        if level != 1.0: mk = [[od[0], od[1], max(0, int(round(od[2] * level)))] + list(od[3:]) if (isinstance(od, (list, tuple)) and len(od) > 2 and isinstance(od[2], (int, float))) else od for od in mk]
        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': mk})
    ob = g.observe(0); f = ob['farms']
    tv = ((_learned_terminal_value(ob) if TV == 3 else _terminal_value(ob)) if (TV and t_end < 719) else 0.0)
    otv = _opp_terminal_value(ob, opp_stream, t_end, t0, level) if (TV >= 2 and TV != 3 and t_end < 719 and OBJ in ('diff', 'pwin')) else 0.0   # tv3 的对手侧 = tv1 的做法(不加)
    if want_all: return ((f[0]['money'] + tv - f[1]['money'] - otv) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv), day_acts, all_acts
    return (f[0]['money'] + tv - f[1]['money'] - otv) if OBJ in ('diff', 'pwin') else f[0]['money'] + tv, day_acts   # diff: 惩罚「抬价便宜了对手」的计划(代理对手仓满, 其钱 = 按模型流在反事实价格上的成交)


def mode_online_stream(s):
    return getattr(s, 'online', False)


class OnlineStream(list):
    online = True


def planned_game(args):
    seed, K, cmode, omode = args
    import kagsim; kagsim.set_fixed_shops(not REAL_SHOPS)
    rng = random.Random(seed)
    base_me, base_opp, opp_mkt = live_plain(seed)
    b = GA.load_agent(os.path.join(DEV, OPP), 'b'); g = kagsim.Game(seed)
    base_P = dict(GA.load_agent(os.path.join(DEV, ME), 'p')._P)
    obs_hist = []; my_orders = []; log = []
    for t0 in range(0, 719, EVERY):
        d = t0 // 24
        obs0 = copy.deepcopy(g.observe(0)); shops = list((obs0.get('town') or {}).get('unlocked_shops') or [])
        if omode == 'oracle': stream = opp_mkt
        else: stream = OnlineStream(infer_opp_stream(obs_hist, my_orders, t0, 30 - d)) if t0 >= 24 else OnlineStream([[] for _ in range(719 - t0)])
        if cmode == 'W': cands = [()] + [tuple(round(rng.uniform(-0.6, 1.5), 3) for _ in range(8)) for _ in range(K - 1)]
        elif cmode == 'W1':   # 结构化: 每个打分特征单独 +/-(8 特征 x 2 方向 = 16 条), 取前 K-1 条(K<=17), 可解释且覆盖均匀
            dirs = [tuple((1.0 if j == i else 0.0) * sgn for j in range(8)) for i in range(8) for sgn in (+1.0, -0.6)]
            cands = [()] + dirs[:K - 1]
        elif cmode == 'W2':   # 结构化 x 两档幅度: 8 特征 x {+1.0, +0.4, -0.6, -0.3} = 32 条, 供两段式筛选
            dirs = [tuple((1.0 if j == i else 0.0) * mag for j in range(8)) for i in range(8) for mag in (1.0, 0.4, -0.6, -0.3)]
            cands = [()] + dirs[:K - 1]
        else: cands = [None] + [perturb_P(base_P, rng) for _ in range(K - 1)]
        best = None
        if STAGE2 > 0:
            pv, pacts, pall = rollout_candidate(seed, obs0, t0, cands[0], stream, shops, cmode, want_all=True)
            scored = [(pv, cands[0])] + [(rollout_candidate(seed, obs0, t0, c, stream, shops, cmode, tail_acts=pall)[0], c) for c in cands[1:]]
            top = [cands[0]] + [c for _, c in sorted(scored[1:], key=lambda x: -x[0])[:STAGE2 - 1]]
            for c in top:
                v, acts = rollout_candidate(seed, obs0, t0, c, stream, shops, cmode) if c is not cands[0] else (pv, pacts)
                if best is None or v > best[0]: best = (v, acts, c)
        else:
            for c in cands:
                v, acts = rollout_candidate(seed, obs0, t0, c, stream, shops, cmode)
                if best is None or v > best[0]: best = (v, acts, c)
        if OBJ == 'pwin' and SCEN > 1:
            finalists = ([best[2]] + [c for c in (top if STAGE2 > 0 else cands) if c is not best[2]])[:max(2, STAGE2 if STAGE2 > 0 else len(cands))]
            LV = (1.0, 0.85, 1.15, 0.9, 1.1, 0.8, 1.2)
            scored = []
            for c in finalists:
                vals = []; acts0 = None
                for i in range(SCEN):
                    v, acts = rollout_candidate(seed, obs0, t0, c, stream, shops, cmode, scen_seed=seed + 7919 * (i + 1), level=LV[i % len(LV)])
                    vals.append(v); acts0 = acts0 or acts
                scored.append((sum(1 for v in vals if v > 0) / len(vals), sum(vals) / len(vals), acts0, c))
            pw, mv, acts0, c = max(scored, key=lambda x: (x[0], x[1]))
            best = (mv, acts0, c)
        log.append((d, round(best[0]), 'plain' if (best[2] in ((), None)) else 'alt', list(best[2]) if isinstance(best[2], (tuple, list)) else str(best[2])))
        for i in range(EVERY):
            t = t0 + i
            if t >= 719: break
            o0 = g.observe(0); obs_hist.append(copy.deepcopy(o0)); my_orders.append(best[1][i].get('market') or [])
            g.step(best[1][i], b.agent(g.observe(1)))
    obs_hist.append(copy.deepcopy(g.observe(0)))
    f = g.observe(0)['farms']
    return seed, base_me, base_opp, f[0]['money'], f[1]['money'], log, {'plain': _PLAIN_TELE, 'planned': (g.telemetry(0), g.telemetry(1))}


def main():
    global HORIZON, EVERY, OBJ, STAGE2, SCEN, TV
    ntowns = int(arg('--towns', 3)); K = int(arg('--K', 8)); procs = int(arg('--procs', 3)); cmode = arg('--cands', 'W'); omode = arg('--opp', 'oracle')
    HORIZON = int(arg('--horizon', 0)); EVERY = int(arg('--every', 24)); OBJ = arg('--obj', 'own'); STAGE2 = int(arg('--stage2', 0)); SCEN = int(arg('--scen', 1)); TV = int(arg('--tv', 0))
    seeds = [int(x) for x in arg('--seeds', '').split(',') if x] or [TRAIN0 + 10000 * (TOWN0 + i) for i in range(ntowns)]   # --seeds a,b,c 覆盖(录带对手用其自身 seed)
    if TV == 3: _vload()   # fork 前预载: 每进程只有一份, 且 1.3s 的加载不落在任何 rollout 计时里
    t0 = time.time()
    with mp.Pool(procs) as p: res = p.map(planned_game, [(s, K, cmode, omode) for s in seeds])
    json.dump([{'seed': s, 'base': (bm, bo), 'planned': (pm, po), 'log': log, 'telemetry': tele} for s, bm, bo, pm, po, log, tele in res], open('/mnt/d/kaggle/data/search/planner_proto_v2_%s_%s_e%d_h%d_%s_s%d_%s_t%d_K%d_sc%d_tv%d%s.json' % (cmode, omode, EVERY, HORIZON, OBJ, STAGE2, OPP.replace('.py',''), TOWN0, K, SCEN, TV, (('_s' + '-'.join(str(x) for x in seeds)) if arg('--seeds', '') else '') + ('_real' if REAL_SHOPS else '')), 'w'))   # 先落盘再打印(坑 93)
    print('=== 原型 v2  候选=%s  对手模型=%s  K=%d  every=%d  horizon=%s  obj=%s  stage2=%d  scen=%d  tv=%d  shops=%s  活体对手=%s  用时 %.0fs' % (cmode, omode, K, EVERY, HORIZON or 'full', OBJ, STAGE2, SCEN, TV, 'REAL' if REAL_SHOPS else 'fixed', OPP, time.time() - t0))
    print('   %-9s %12s %12s | %12s %12s | %9s %9s' % ('城', '纯vN 我方', '纯vN 对手', '规划 我方', '规划 对手', 'Δ我方钱', 'Δ钱差'))
    tot = 0.0
    for seed, bm, bo, pm, po, log, tele in res:
        tot += (pm - po) - (bm - bo)
        print('   %-9d %12.0f %12.0f | %12.0f %12.0f | %+9.0f %+9.0f   选中非plain %d/%d' % (seed, bm, bo, pm, po, pm - bm, (pm - po) - (bm - bo), sum(1 for e in log if e[2] == 'alt'), len(log)))
    print('   均 Δ钱差 %+.0f/局   (v1 基准: 候选=W, 对手=oracle => +1,514)' % (tot / len(res)))


if __name__ == '__main__':
    main()
