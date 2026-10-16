# -*- coding: utf-8 -*-
# 步骤 2(0924):把「神谕对手供给」换成【线上真能拿到的信念】—— d9 签名 → 活体带库匹配 → 供给曲线 → DP 排程 → 用真实供给结算。
#   与 dp_margin_batch(合成缩放 eps)的区别: 这里的信念误差是真实匹配误差, 不是人造的。
#   变体: 最优 1 条 / top-K 逐点均值 / top-K 逐点分位(q10,q25) × 整体取偏 BIAS;参照臂 = plain(身体自带卖法) 与 dp_exact(神谕)。
#   顺带报每个变体在 d24 的实际信念偏差(信念累计/真实累计), 用来把它定位到信念曲线上的哪一点。
#   用法: N=32 NPROC=8 DP_AG=<身体> [DP_OPP_AG=<对手>] OUT=<目录> python rl/market/dp_match.py
import os, sys, json, zlib, base64, collections, multiprocessing as mp, time, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/rl/market')
os.environ.setdefault('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json')
N = int(os.environ.get('N', '32')); NPROC = int(os.environ.get('NPROC', '8')); SEED0 = int(os.environ.get('SEED0', '3400001'))
T0 = int(os.environ.get('T0', '216'))                     # 信念只能从 216 起(带库 from=216)
TOPK = int(os.environ.get('TOPK', '5'))
AG = os.environ.get('DP_AG', '/home/mio/kaggriculture/dev/ext_ahmed56.py')
OPP_AG = os.environ.get('DP_OPP_AG', '') or None
OPP_ENV = json.loads(os.environ['DP_OPP_ENV']) if os.environ.get('DP_OPP_ENV') else {}
ENV = json.loads(os.environ['DP_ENV']) if os.environ.get('DP_ENV') else {}
LIBF = os.environ.get('LIB', '/mnt/d/kaggle/data/index/live_opp_lib_v4.json')
OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/analysis/rl/dp_match'); os.makedirs(OUT, exist_ok=True)
ITEMS9 = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SIGIDX = list(range(1, 8))                                # 签名 = DP 的 7 个品类(去掉麦: 净买入;去掉肥: 不在 DP_ITEMS 里)
# 带库存的是【挂单】, 引擎按可卖量截断后才是【成交】。0924 实测(thomas v13 与 ahmed V56 两支血统读数一致到小数点后两位,
# ⇒ 这是引擎/市场的性质, 不是 agent 的性质):挂单/成交 = 奶 2.00 · 毛 1.74 · 莓 3.08 · 瓜 6.00 · 蛋 1.00。
ORD2REAL = json.loads(os.environ['ORD2REAL']) if os.environ.get('ORD2REAL') else {
    'MILK': 2.00, 'WOOL': 1.74, 'STRAWBERRY': 3.08, 'MELON': 6.00, 'EGG': 1.00, 'CARROT': 1.0, 'TOMATO': 1.0}
CALIB = os.environ.get('CALIB', '1') == '1'               # 0 = 不做挂单→成交折算(复现 0924 的负结果)
VARIANTS = [('best', 1, None, 1.0), ('mean5', TOPK, 'mean', 1.0), ('mean5b90', TOPK, 'mean', 0.9), ('mean5b80', TOPK, 'mean', 0.8),
            ('q25', TOPK, 0.25, 1.0), ('q10', TOPK, 0.10, 1.0)]
# 0924:分解「量级误差」与「时序误差」—— 把信念按 w 步分桶后桶内摊平(总量不变, 桶内时序信息被抹掉)。
#   o_* 用【本局真实成交流】只降时间分辨率 ⇒ 单独量出 DP 的收益里有多少依赖逐步时序;m_*_s 是匹配信念再降分辨率。
SMOOTH = [('o_s6', 'true', 6), ('o_s24', 'true', 24), ('o_s48', 'true', 48), ('o_s96', 'true', 96), ('m_mean5_s24', 'match', 24)]
ONLY_SMOOTH = os.environ.get('ONLY_SMOOTH', '0') == '1'   # 1 = 只跑 SMOOTH 组(省时)
# 0924:开环 DP 在 216 步一次性排完全程, 信念错了就一路错到底。线上真实形态是 MPC —— 每 MPC_STEPS 步用
#   【当前真实市场库存 + 真实仓存】(都在观测里)重解一次, 只执行本窗口, 未来仍用信念。这才是能进包的东西。
MPC = os.environ.get('MPC', '0') == '1'
MPC_STEPS = int(os.environ.get('MPC_STEPS', '24'))
MPC_ARMS = [('mpc_match', 'match', 0), ('mpc_match_recal', 'match', 1), ('mpc_oracle', 'true', 0)]   # oracle 臂 = MPC 自身的上界(未来也给真值)
RECAL_CLIP = (float(os.environ.get('RECAL_LO', '0.4')), float(os.environ.get('RECAL_HI', '2.5')))


def bucketize(stream, t_end, w):
    """{t: q} → 按 w 步分桶后桶内均摊(w=0 表示整段摊平);总量精确保持。"""
    ts = [t for t in range(T0, t_end + 1)]
    tot = {}
    for t, q in stream.items():
        if T0 <= t <= t_end: tot[(t - T0) // w if w else 0] = tot.get((t - T0) // w if w else 0, 0) + q
    out = {}
    for b, q in tot.items():
        lo = T0 + b * w if w else T0; hi = min(lo + w - 1, t_end) if w else t_end
        n = hi - lo + 1; base, rem = divmod(int(q), n)
        for i, t in enumerate(range(lo, hi + 1)):
            v = base + (1 if i < rem else 0)
            if v: out[t] = out.get(t, 0) + v
    return out
_L = None


def lib():
    global _L
    if _L is None: _L = json.load(open(LIBF))
    return _L


def tape_cum(i):
    """库带 i → {item: [每步累计卖单件数]}(带从 from=216 起, 之前按 0)"""
    L = lib(); FROM = int(L.get('from', 0) or 0)
    acts = json.loads(zlib.decompress(base64.b64decode(L['tapes'][i]['z'])).decode('utf-8'))
    import sell_dp as SD
    cum = {it: [0] * (SD.LAST + 2) for it in SD.DP_ITEMS}; run = {it: 0 for it in SD.DP_ITEMS}
    for t in range(SD.LAST + 2):
        if FROM <= t < FROM + len(acts):
            for o in ((acts[t - FROM] or {}).get('market') or []):
                if o and o[0] == 'SELL' and len(o) > 2 and o[1] in run: run[o[1]] += int(o[2])
        for it in SD.DP_ITEMS: cum[it][t] = run[it]
    return cum


def advance(item, I, s, o, drain):
    """逐字复刻 dp_margin.settle 的单步库存演化(交错分支按价 >1 才抬库存, 单边分支无条件抬)。"""
    import market_exact as MX
    if s and o:
        me, op = s, o
        while me > 0 or op > 0:
            if me > 0:
                p = MX.price(item, I); me -= 1; I += (p > 1)
            if op > 0:
                p = MX.price(item, I); op -= 1; I += (p > 1)
    elif s: I += s
    elif o: I += o
    return I - drain


def mpc_schedule(SD, item, inv0, stock0, arrivals, belief, opp, drains, recal=0):
    """每 MPC_STEPS 步用真实库存/仓存重解, 只执行本窗口;未来用 belief。
       recal=1: 用「已观测到的对手累计成交 / 信念在同一时点的累计」在线重标定未来信念(线上这两个量都拿得到)。"""
    I = inv0; stock = stock0; out = {}
    for d in range(T0, SD.LAST + 1, MPC_STEPS):
        bel = belief
        if recal and d > T0:
            seen = sum(q for t, q in opp.items() if T0 <= t < d)
            pred = sum(q for t, q in belief.items() if T0 <= t < d)
            if pred > 0:
                k = min(max(seen / pred, RECAL_CLIP[0]), RECAL_CLIP[1])
                bel = {t: max(1, int(round(q * k))) for t, q in belief.items() if t >= d}
        sb, _ = SD.solve(item, d, I, stock, arrivals, bel, drains)
        for t in range(d, min(d + MPC_STEPS, SD.LAST + 1)):
            q = int(sb.get(t, 0)); stock += int(arrivals.get(t, 0)) - q
            if q: out[t] = q
            I = advance(item, I, q, int(opp.get(t, 0)), drains[t])
    return out


def quant(xs, q):
    xs = sorted(xs)
    if not xs: return 0.0
    p = q * (len(xs) - 1); lo = int(p); hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (p - lo)


def one(seed):
    f = '%s/%d.json' % (OUT, seed)
    if os.path.exists(f): return f
    import sell_dp as SD, market_exact as MX
    from dp_margin import settle
    t0 = time.time()
    os.environ['DP_SUPP'] = '2'
    import importlib; importlib.reload(SD)
    P = SD.extract_streams(AG, ENV, seed, opp_env=OPP_ENV, opp_path=OPP_AG)
    shops = P['obs'][T0]['shops']; L = lib()
    key3 = '%s|%s|%s|1' % (shops[0], shops[1], shops[2]) if len(shops) > 2 else None
    key2 = '%s|%s|1' % (shops[0], shops[1])
    idxs = list((key3 and L['index'].get(key3)) or []) or list(L['index'].get(key2) or [])
    obs = [sum(q for t, q in P['opp_orders'][ITEMS9[i]].items() if t < T0) for i in SIGIDX]   # 对手 T0 前累计成交卖出 = 线上可观测签名
    sc = []
    for i in idxs:
        sg = L['tapes'][i]['sig'].get(str(T0)) or L['tapes'][i]['sig'].get('216')
        if not sg: continue
        sc.append((sum(abs(int(sg[j]) - obs[k]) for k, j in enumerate(SIGIDX)), i))
    sc.sort(); top = [i for _, i in sc[:TOPK]]
    cums = [tape_cum(i) for i in top]
    rec = {'seed': seed, 'shops': shops, 'ncand': len(idxs), 'nmatch': len(top),
           'lin': [L['tapes'][i]['lin'] for i in top], 'sigerr': [s for s, _ in sc[:TOPK]]}
    tot = collections.Counter(); per = {}; bias = collections.defaultdict(list)
    for it in SD.DP_ITEMS:
        drains = {t: MX.drain_at(it, t, shops) for t in range(T0, SD.LAST + 1)}
        inv0 = P['obs'][T0]['inv'][it]; stock0 = P['shed'][T0].get(it, 0); opp = P['opp_orders'][it]
        res = {'plain': settle(it, T0, inv0, P['sold'][it], opp, drains)}
        sched, _ = SD.solve(it, T0, inv0, stock0, P['arrivals'][it], opp, drains)
        res['dp_exact'] = settle(it, T0, inv0, sched, opp, drains)
        true_c24 = sum(q for t, q in opp.items() if t <= 24 * 24 - 1)

        def match_belief(k, agg, b):
            cs = cums[:k]
            if not cs: return None
            bel = {}; prev = 0.0
            r = ORD2REAL.get(it, 1.0) if CALIB else 1.0                # 挂单 → 成交 折算
            for t in range(T0, SD.LAST + 1):
                vals = [(c[it][t] - c[it][T0 - 1]) / r for c in cs]     # 每条候选从 T0 起的累计供给
                v = (st.mean(vals) if agg == 'mean' else (vals[0] if agg is None else quant(vals, agg))) * b
                v = max(v, prev); d = int(round(v - prev))
                if d > 0: bel[t] = d
                prev = v
            return bel

        def run_belief(key, bel):
            sb, _ = SD.solve(it, T0, inv0, stock0, P['arrivals'][it], bel, drains)
            res[key] = settle(it, T0, inv0, sb, opp, drains)
            c24 = sum(q for t, q in bel.items() if t <= 24 * 24 - 1)
            if true_c24 > 0: bias[key].append(c24 / true_c24)

        for tag, k, agg, b in ([] if ONLY_SMOOTH else VARIANTS):
            bel = match_belief(k, agg, b)
            if bel is not None: run_belief('m_' + tag, bel)
        for tag, src, w in ([] if MPC else SMOOTH):
            bel = opp if src == 'true' else match_belief(TOPK, 'mean', 1.0)
            if bel is None: continue
            run_belief(tag, bucketize(bel, SD.LAST, w))
        for tag, src, rc in (MPC_ARMS if MPC else []):
            bel = opp if src == 'true' else match_belief(TOPK, 'mean', 1.0)
            if bel is None: continue
            sb = mpc_schedule(SD, it, inv0, stock0, P['arrivals'][it], bel, opp, drains, recal=rc)
            res[tag] = settle(it, T0, inv0, sb, opp, drains)
            c24 = sum(q for t, q in bel.items() if t <= 24 * 24 - 1)
            if true_c24 > 0: bias[tag].append(c24 / true_c24)
        per[it] = {k: (v[0] - v[1]) for k, v in res.items()}
        for k, v in res.items(): tot[k + '_me'] += v[0]; tot[k + '_op'] += v[1]
    rec['per_item'] = per; rec['secs'] = round(time.time() - t0, 1)
    rec['bias24'] = {k: round(st.mean(v), 3) for k, v in bias.items() if v}
    rec['margin'] = {k: tot[k + '_me'] - tot[k + '_op'] for k in set(x.rsplit('_', 1)[0] for x in tot)}
    json.dump(rec, open(f, 'w')); return f


if __name__ == '__main__':
    seeds = [SEED0 + i for i in range(N)]
    todo = [s for s in seeds if not os.path.exists('%s/%d.json' % (OUT, s))]
    print('步骤 2 真实匹配信念: 待跑 %d / %d  (T0=%d, TOPK=%d)' % (len(todo), len(seeds), T0, TOPK), flush=True); t0 = time.time()
    if todo:
        with mp.Pool(NPROC, maxtasksperchild=2) as pool:
            for i, _ in enumerate(pool.imap_unordered(one, todo, chunksize=1)):
                if (i + 1) % 8 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(todo), time.time() - t0), flush=True)
    rec = [json.load(open('%s/%d.json' % (OUT, s))) for s in seeds if os.path.exists('%s/%d.json' % (OUT, s))]
    if not rec: sys.exit(0)
    print('==== %d 局;每局候选带 中位 %d 条, 取 top%d;血统 %s' % (
        len(rec), st.median([r['ncand'] for r in rec]), TOPK,
        dict(collections.Counter(l for r in rec for l in r['lin']))))
    keys = ['plain', 'dp_exact'] + ['m_' + v[0] for v in VARIANTS] + [s[0] for s in SMOOTH] + [a[0] for a in MPC_ARMS]
    keys = [k for k in keys if k in rec[0]['margin']]
    for k in keys:
        v = [r['margin'][k] for r in rec]
        line = '  %-10s 钱差 均 %+7.0f  中位 %+7.0f' % (k, st.mean(v), st.median(v))
        if k != 'plain':
            d = [r['margin'][k] - r['margin']['plain'] for r in rec]
            m = st.mean(d); sd = st.pstdev(d); se = sd / len(d) ** 0.5
            line += '  |【−plain】%+7.0f  SE %4.0f  t %6.2f  正 %2d/%d' % (m, se, m / se if se else 0, sum(1 for x in d if x > 0), len(d))
        b = [r['bias24'].get(k) for r in rec if r.get('bias24', {}).get(k)]
        if b: line += '  | d24 信念/真实 %.2f' % st.mean(b)
        print(line)
