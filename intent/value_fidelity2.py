# -*- coding: utf-8 -*-
# 值模型保真度 v2(0920 夜, USER「先跑 A: 修仪器」):在同一批「同局同步不同候选 → 真实终局差额」的答案上, 比较
#   我方侧表示 {原始路线带 | 本体执行带(book 强制续跑里 thomas 底盘真实执行该候选的动作, 来自【别的种子/别的未来】)}
#   × 对手侧表示 {表路线模型 | 本局对手真带(神谕) | book 局对手带(跨未来活体)}
#   × 未来 {真实店序 | S=16 采样}
#   的 rollout 预测: 同局 Spearman ρ / top-1 真实胜率 / top-1 遗憾 / 差额绝对误差。
#   用法: PKG=<包> DIR=analysis/h2h_h12_thomas2945 TAPES=analysis/book_thomas_tapes STEP=216 [S=16] python intent/value_fidelity2.py
import os, sys, json, glob, random, types, math, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; DIR = os.environ['DIR']; TAPES = os.environ.get('TAPES', '/mnt/d/kaggle/data/analysis/book_thomas_tapes'); STEP = int(os.environ.get('STEP', '216')); S = int(os.environ.get('S', '16'))
HOOK_A = "        v = value(rid); ne += 1\n"; HOOK_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best,"


def load_ours(path):
    txt = open(path, encoding='utf-8').read()
    txt = txt.replace(HOOK_A, "        v = value(rid); ne += 1; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n", 1).replace(HOOK_B, "    best = _J1.get('force', {}).get(step, best)\n" + HOOK_B, 1)
    mod = types.ModuleType('ours_vf2'); mod.__file__ = path; sys.modules['ours_vf2'] = mod; exec(compile(txt, path, 'exec'), mod.__dict__); return mod


def spearman(x, y):
    n = len(x)
    if n < 3: return float('nan')
    def rk(v):
        o = sorted(range(n), key=lambda i: v[i]); r = [0.0] * n; i = 0
        while i < n:
            j = i
            while j + 1 < n and v[o[j + 1]] == v[o[i]]: j += 1
            for k in range(i, j + 1): r[o[k]] = (i + j) / 2.0
            i = j + 1
        return r
    rx, ry = rk(x), rk(y); mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry)); sxx = sum((a - mx) ** 2 for a in rx); syy = sum((b - my) ** 2 for b in ry)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else float('nan')


A = load_ours(PKG); m, c = A._j1_engine(); A._corpus_load(); REC = c['REC']
enc_cache = {}
def enc_raw(rid):
    if rid not in enc_cache:
        if rid >= 10000: A._corpus_get(rid)
        enc_cache[rid] = m.encode_tape(A._j1_full_route(rid), 719, c)
    return enc_cache[rid]


def roll(S_est, my, a_tape, b_tape, shops, off, n):
    m.set_shop_schedule(shops); L = m.Lite(1); L.set_flat(S_est, 0)
    a, b = (a_tape, b_tape) if my == 0 else (b_tape, a_tape)
    m0, m1, _ = L.rollout(a[off:], b[off:], n); m.set_shop_schedule([])
    return (m0 - m1) if my == 0 else (m1 - m0)


def value(S_est, my, cand_tapes, models, futs, off, n, obj):
    tot = 0.0; k = 0; w = 0
    for A_ in cand_tapes:
        for B in models:
            for sh in futs:
                mg = roll(S_est, my, A_, B, sh, off, n); tot += mg; k += 1; w += 1 if mg > 0 else 0
    return (w / max(1, k) + 1e-7 * tot / max(1, k)) if obj == 'win' else tot / max(1, k)


LIVE = json.load(open('/mnt/d/kaggle/data/index/live_opp_lib.json')); live_enc = {}
def live_models(obs, opp_tape, my, known, step, K=3):
    key = '%s|%s|%d' % (known[0], known[1], 1 - my); idxs = list(LIVE['index'].get(key) or [])
    if not idxs: return []
    try:   # 追踪文件无我方带 ⇒ 用对手真带单独跑得到的净供给当「推断签名」(与 _opp_infer 同口径, 误差 0-3 件)
        PZ = [{'farmer': ['PASS'], 'hands': [], 'market': []}] * step; Ao = m.encode_tape(opp_tape[:step], step, c); Z = m.encode_tape(PZ, step, c)
        def inv_of(tape_a, tape_b):
            m.set_shop_schedule(known); L = m.Lite(1); L.rollout(tape_a, tape_b, step); Sx = L.observe_flat(); m.set_shop_schedule([]); return [int(Sx[12 + i]) for i in range(9)]
        a1 = inv_of(Z, Ao) if my == 0 else inv_of(Ao, Z); a0 = inv_of(Z, Z)
        inferred = [x - y for x, y in zip(a1, a0)]
        idxs.sort(key=lambda i: sum(abs(a - b) for a, b in zip((LIVE['tapes'][i].get('sig') or {}).get(str(step)) or [0] * 9, inferred)))
    except Exception: pass
    out = []
    for i in idxs[:K]:
        if i not in live_enc:
            import zlib, base64
            live_enc[i] = m.encode_tape(json.loads(zlib.decompress(base64.b64decode(LIVE['tapes'][i]['z'])).decode('utf-8')), 719, c)
        out.append(live_enc[i])
    return out


res = {}; games = 0; skipped = 0
for tf in sorted(glob.glob('%s/*_t%d.json' % (DIR, STEP))):
    r = json.load(open(tf)); obs = r.get('obs_at')
    if not obs: continue
    stem = os.path.basename(tf)[:-len('_t%d.json' % STEP)]
    forced = [json.load(open(f)) for f in glob.glob('%s/%s_o%d_*.json' % (DIR, stem, STEP))]
    chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
    truth = {int(x['rid']): x['margin'] for x in forced}
    if chosen is not None: truth[int(chosen)] = r['margin']
    my = r['seat']; shops = list(r['shops']); eid = '%d_%s' % (my, '_'.join(shops[:3]))
    # 本体执行带 / book 局对手带(两条采样未来)
    ex = {}; bopp = {}
    for rid in list(truth):
        tps = []; ops = []
        for k in range(2):
            f = '%s/%s_f%d_%d.json' % (TAPES, eid, k, rid)
            if os.path.exists(f):
                x = json.load(open(f)); tps.append(m.encode_tape(x['my_tape'], 719, c)); ops.append(m.encode_tape(x['opp_tape'], 719, c))
        if tps: ex[rid] = tps; bopp[rid] = ops
    rids = [x for x in truth if x in ex]
    if len(rids) < 4: skipped += 1; continue
    S_est = m.encode_state(obs, my, c, obs.get('private')); off = STEP * REC; n = 719 - STEP
    T_opp = m.encode_tape(r['opp_tape'], 719, c)
    known = list(((obs.get('town') or {}).get('unlocked_shops')) or [])
    rng = random.Random(STEP * 7919 + sum(m.SHOPS.index(x) for x in known if x in m.SHOPS)); futs = [list(known) + [rng.choice(m.SHOPS) for _ in range(8 - len(known))] for _ in range(S)]
    table_pick = A._resolve_pick(A.TABLE.get(tuple(known[:2]), 0)); tc = (A._R.get('tape_cands') or {}).get('|'.join(known[:2]), [])
    ids = [table_pick] + [int(x.get('id')) for x in tc] + [0]; seen = []
    for i in ids:
        if i in A.ROUTES and i not in seen: seen.append(i)
    table_models = [enc_raw(i) for i in seen[:3]]
    all_bopp = [t for rid in rids for t in bopp[rid]][:6]      # 跨未来活体对手带池(本条目 book 局里 thomas 的真实动作)
    lm = live_models(obs, r['opp_tape'], my, known, STEP)
    V = {}
    for rid in rids:
        raw = enc_raw(rid); exs = ex[rid]
        V.setdefault('原始带|神谕对手|真未来', {})[rid] = roll(S_est, my, raw, T_opp, shops, off, n)
        V.setdefault('执行带|神谕对手|真未来', {})[rid] = st.mean(roll(S_est, my, t, T_opp, shops, off, n) for t in exs)
        V.setdefault('执行带|book局对手带|真未来', {})[rid] = st.mean(roll(S_est, my, t, o, shops, off, n) for t, o in zip(exs, bopp[rid]))
        V.setdefault('原始带|表模型|S16·胜率(现役法)', {})[rid] = value(S_est, my, [raw], table_models, futs, off, n, 'win')
        V.setdefault('原始带|神谕对手|S16·差额', {})[rid] = value(S_est, my, [raw], [T_opp], futs, off, n, 'margin')
        V.setdefault('执行带|神谕对手|S16·差额', {})[rid] = value(S_est, my, exs, [T_opp], futs, off, n, 'margin')
        V.setdefault('执行带|活体对手带|S16·差额', {})[rid] = value(S_est, my, exs, all_bopp[:3], futs, off, n, 'margin')
        V.setdefault('执行带|活体对手带|S16·胜率', {})[rid] = value(S_est, my, exs, all_bopp[:3], futs, off, n, 'win')
        if lm: V.setdefault('执行带|h13活体库(前两店+签名)|S16·胜率', {})[rid] = value(S_est, my, exs, lm, futs, off, n, 'win')
        if lm: V.setdefault('原始带|h13活体库(前两店+签名)|S16·胜率', {})[rid] = value(S_est, my, [raw], lm, futs, off, n, 'win')
    tm = [truth[x] for x in rids]; best = max(tm)
    for name, v in V.items():
        vv = [v[x] for x in rids]; top = max(rids, key=lambda x: (v[x], -x)); rho = spearman(vv, tm)
        d = res.setdefault(name, {'rho': [], 'regret': [], 'topwin': 0, 'n': 0, 'mae': []})
        d['rho'].append(0.0 if math.isnan(rho) else rho); d['regret'].append(best - truth[top]); d['topwin'] += int(truth[top] > 0); d['n'] += 1
        if '真未来' in name: d['mae'].append(st.mean(abs(v[x] - truth[x]) for x in rids))
    games += 1
    print('局 %s: %d 候选 真实 %s' % (stem, len(rids), ' '.join('%d:%+.1fk' % (x, truth[x] / 1000) for x in rids)), flush=True)
print('==== 保真度 v2 @%d: %d 局(跳过 %d 局候选不足), S=%d' % (STEP, games, skipped, S))
print('  %-34s %6s %8s %10s %8s %10s' % ('值函数', '局数', 'ρ均值', 'top1遗憾均', 'top1胜率', '差额MAE'))
for name, d in res.items():
    print('  %-34s %6d %8.3f %+10.0f %7.0f%% %10s' % (name, d['n'], st.mean(d['rho']), st.mean(d['regret']), 100 * d['topwin'] / d['n'], ('%.0f' % st.mean(d['mae'])) if d['mae'] else '-'))
