# -*- coding: utf-8 -*-
# 值模型保真度(0920):用 h2h_oracle 的强制续跑结果(同一局、同一步、8 个候选各自的【真实】终局差额)当标准答案,
#   离线重算几种 rollout 值函数(默认表模型 / 差额目标 / 神谕对手带 / 前沿活体带池模型), 报每种的 Spearman 序相关、top-1 遗憾、top-1 胜率
#   ⇒ 回答「值模型排不对是因为对手模型太弱(饱和)还是 Lite 回放本身不保真」。
#   用法: PKG=<包> DIR=analysis/h2h_h12_thomas2945 STEP=216 [POOL=analysis/panel_thomas_h8] [S=16] python intent/value_fidelity.py
import os, sys, json, glob, random, types, math
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; DIR = os.environ['DIR']; STEP = int(os.environ.get('STEP', '216')); POOL = os.environ.get('POOL', '/mnt/d/kaggle/data/analysis/panel_thomas_h8'); S = int(os.environ.get('S', '16'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
HOOK_A = "        v = value(rid); ne += 1\n"; HOOK_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best,"


def load_ours(path):
    txt = open(path, encoding='utf-8').read()
    txt = txt.replace(HOOK_A, "        v = value(rid); ne += 1; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n", 1).replace(HOOK_B, "    best = _J1.get('force', {}).get(step, best)\n" + HOOK_B, 1)
    mod = types.ModuleType('ours_vf'); mod.__file__ = path; sys.modules['ours_vf'] = mod; exec(compile(txt, path, 'exec'), mod.__dict__); return mod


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


A = load_ours(PKG); m, c = A._j1_engine(); A._corpus_load()
REC = c['REC']
pool = [json.load(open(f)) for f in glob.glob(POOL + '/*.json')] if POOL else []
enc_cache = {}
def enc(rid):
    if rid not in enc_cache:
        if rid >= 10000: A._corpus_get(rid)
        enc_cache[rid] = m.encode_tape(A._j1_full_route(rid), 719, c)
    return enc_cache[rid]


def rollout_value(S_est, my, cand_tape, models, futures, off, n):
    tot = 0.0; k = 0; w = 0
    for B in models:
        for sh in futures:
            m.set_shop_schedule(sh); L = m.Lite(1); L.set_flat(S_est, 0)
            a, b = (cand_tape, B) if my == 0 else (B, cand_tape)
            m0, m1, _ = L.rollout(a[off:], b[off:], n); mg = (m0 - m1) if my == 0 else (m1 - m0); tot += mg; k += 1; w += 1 if mg > 0 else 0
    return w / max(1, k), tot / max(1, k)


res = {}; games = 0
for tf in sorted(glob.glob('%s/*_t%d.json' % (DIR, STEP))):
    r = json.load(open(tf)); obs = r.get('obs_at')
    if not obs: continue
    stem = os.path.basename(tf)[:-len('_t%d.json' % STEP)]
    forced = [json.load(open(f)) for f in glob.glob('%s/%s_o%d_*.json' % (DIR, stem, STEP))]
    if len(forced) < 4: continue
    chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
    truth = {int(x['rid']): x['margin'] for x in forced}
    if chosen is not None: truth[int(chosen)] = r['margin']
    my = r['seat']; shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])
    S_est = m.encode_state(obs, my, c, obs.get('private'))
    rng = random.Random(STEP * 7919 + sum(m.SHOPS.index(x) for x in shops if x in m.SHOPS))
    futures = [list(shops) + [rng.choice(m.SHOPS) for _ in range(8 - len(shops))] for _ in range(S)]
    off = STEP * REC; n = 719 - STEP
    # 模型集
    table_pick = A._resolve_pick(A.TABLE.get(tuple(shops[:2]), 0)); tc = (A._R.get('tape_cands') or {}).get('|'.join(shops[:2]), [])
    ids = [table_pick] + [int(x.get('id')) for x in tc] + [0]; seen = []
    for i in ids:
        if i in A.ROUTES and i not in seen: seen.append(i)
    default_models = [enc(i) for i in seen[:3]]
    oracle_models = [m.encode_tape(r['opp_tape'], 719, c)]
    same_pre = [p for p in pool if p['shops'][:2] == r['shops'][:2] and int(p['seat']) == 1 - my and p['seed'] != r['seed']]
    pool_models = [m.encode_tape(p['tape'], 719, c) for p in same_pre[:3]]
    fams = {'默认表模型': default_models, '神谕(本局对手真带)': oracle_models, '前沿活体带池(同前缀同席位)': pool_models}
    vals = {}
    for name, models in fams.items():
        if not models: continue
        for rid in truth:
            wf, mg = rollout_value(S_est, my, enc(rid), models, futures, off, n)
            vals.setdefault(name + '·胜率', {})[rid] = wf; vals.setdefault(name + '·差额', {})[rid] = mg
    pv = (r.get('vals') or {}).get(str(STEP), {})
    vals['包内记录值'] = {rid: pv.get(str(rid), float('nan')) for rid in truth}
    rids = sorted(truth); tm = [truth[x] for x in rids]; best = max(tm)
    for name, v in vals.items():
        vv = [v.get(x, float('nan')) for x in rids]
        if any(isinstance(x, float) and math.isnan(x) for x in vv): continue
        top = max(rids, key=lambda x: (v[x], -x)); rho = spearman(vv, tm)
        d = res.setdefault(name, {'rho': [], 'regret': [], 'topwin': 0, 'n': 0, 'sat': []})
        d['rho'].append(rho if not math.isnan(rho) else 0.0); d['regret'].append(best - truth[top]); d['topwin'] += int(truth[top] > 0); d['n'] += 1
        d['sat'].append(sum(1 for x in vv if x >= 0.95) / len(vv) if '胜率' in name or name == '包内记录值' else 0)
    games += 1
    print('局 %s: 真实差额 %s | 最好 %+.0f' % (stem, ' '.join('%s:%+.1fk' % (x, truth[x] / 1000) for x in rids), best), flush=True)
print('==== 值模型保真度 @step %d, %d 局, S=%d 未来店序' % (STEP, games, S))
print('  %-30s %6s %8s %10s %8s' % ('值函数', '局数', 'ρ均值', 'top1遗憾均', 'top1胜率'))
for name, d in res.items():
    print('  %-30s %6d %8.3f %+10.0f %7.0f%%  (≥0.95 饱和占比均 %.2f)' % (name, d['n'], sum(d['rho']) / d['n'], sum(d['regret']) / d['n'], 100 * d['topwin'] / d['n'], sum(d['sat']) / d['n']))
print('  (参考) 随机挑: 遗憾 ≈ 最好 − 均值;神谕挑: 遗憾 0')
