# -*- coding: utf-8 -*-
# 候选特征 vs 真实差额(0920):h2h_oracle 的强制续跑给了「同一局同一步、不同候选 → 真实终局差额」;本脚本给每个候选算带内特征(STEP 后 种植/买畜/买地/施肥/卖单 计数, 按品类)
#   与店序/对手签名交叉, 看哪些特征在【同局内】与真实差额相关(Spearman 平均), 并做留一局线性排序器的 top-1 遗憾 ⇒ 判断能否用简单规则/线性打分替代饱和的 rollout 值。
#   用法: PKG=<包> DIR=analysis/h2h_h12_thomas2945 STEP=216 python intent/cand_features.py
import os, sys, json, glob, types, math, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; DIR = os.environ['DIR']; STEP = int(os.environ.get('STEP', '216'))
HOOK_A = "        v = value(rid); ne += 1\n"; HOOK_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best,"


def load_ours(path):
    txt = open(path, encoding='utf-8').read()
    txt = txt.replace(HOOK_A, "        v = value(rid); ne += 1; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n", 1).replace(HOOK_B, "    best = _J1.get('force', {}).get(step, best)\n" + HOOK_B, 1)
    mod = types.ModuleType('ours_cf'); mod.__file__ = path; sys.modules['ours_cf'] = mod; exec(compile(txt, path, 'exec'), mod.__dict__); return mod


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


A = load_ours(PKG); A._corpus_load()
CROPS = ['WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO']; ANIMALS = ['COW', 'SHEEP', 'CHICKEN']; PRODS = ['MILK', 'WOOL', 'EGG']


def feats(tape, step):
    f = collections.Counter()
    for t in range(step, min(719, len(tape))):
        a = tape[t] or {}
        for u in [a.get('farmer') or []] + list(a.get('hands') or []):
            if not u: continue
            op = u[0]
            if op == 'PLANT' and len(u) > 1: f['plant_' + str(u[1])] += 1
            elif op in ('WATER', 'FERTILIZE', 'HARVEST', 'CARE', 'FEED', 'MOVE', 'DROP', 'PICKUP'): f[op] += 1
        for o in a.get('market') or []:
            if not o: continue
            if o[0] == 'BUY_ANIMAL': f['buy_' + str(o[1])] += int(o[2]) if len(o) > 2 else 1
            elif o[0] == 'BUY_LAND': f['buy_land'] += 1
            elif o[0] == 'SELL' and len(o) > 2: f['sell_' + str(o[1])] += int(o[2])
            elif o[0] == 'BUY_PRODUCT' and len(o) > 2: f['buyp_' + str(o[1])] += int(o[2])
            elif o[0] == 'HIRE': f['hire'] += int(o[1]) if len(o) > 1 else 1
    return f


games = []
for tf in sorted(glob.glob('%s/*_t%d.json' % (DIR, STEP))):
    r = json.load(open(tf)); stem = os.path.basename(tf)[:-len('_t%d.json' % STEP)]
    forced = [json.load(open(f)) for f in glob.glob('%s/%s_o%d_*.json' % (DIR, stem, STEP))]
    if len(forced) < 4: continue
    chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
    truth = {int(x['rid']): x['margin'] for x in forced}
    if chosen is not None: truth[int(chosen)] = r['margin']
    rows = []
    for rid, mg in truth.items():
        if rid >= 10000: A._corpus_get(rid)
        rows.append((rid, mg, feats(A._j1_full_route(rid), STEP)))
    games.append({'g': stem, 'shops': r['shops'], 'rows': rows, 'won': r['won']})
keys = sorted({k for g in games for _, _, f in g['rows'] for k in f})
print('%d 局, %d 个特征' % (len(games), len(keys)))
# 同局内 Spearman(特征 vs 真差额), 只算该局内特征有差异的
res = {}
for k in keys:
    rs = []
    for g in games:
        x = [f.get(k, 0) for _, _, f in g['rows']]; y = [mg for _, mg, _ in g['rows']]
        if len(set(x)) < 2: continue
        rho = spearman(x, y)
        if not math.isnan(rho): rs.append(rho)
    if len(rs) >= 8: res[k] = (sum(rs) / len(rs), len(rs))
print('  %-22s %8s %6s' % ('特征', 'ρ均值', '局数'))
for k, (rho, n) in sorted(res.items(), key=lambda kv: -abs(kv[1][0]))[:25]: print('  %-22s %+8.3f %6d' % (k, rho, n))
# 店序交叉: 番茄相关店(PIZZA/FARMERS)数 × plant_TOMATO
for cond_name, cond in (('披萨+农贸 ≥2', lambda s: sum(1 for x in s if x in ('PIZZA_SHOP', 'FARMERS_MARKET')) >= 2), ('披萨+农贸 ≤1', lambda s: sum(1 for x in s if x in ('PIZZA_SHOP', 'FARMERS_MARKET')) <= 1),
                        ('奶店(冰淇淋/披萨/思慕雪) ≥2', lambda s: sum(1 for x in s if x in ('ICE_CREAM_SHOP', 'PIZZA_SHOP', 'SMOOTHIE_SHOP')) >= 2), ('毛线店 ≥1', lambda s: 'YARN_STORE' in s)):
    for k in ('plant_TOMATO', 'plant_CARROT', 'plant_MELON', 'buy_COW', 'buy_SHEEP', 'buy_CHICKEN', 'plant_STRAWBERRY'):
        rs = []
        for g in games:
            if not cond(g['shops']): continue
            x = [f.get(k, 0) for _, _, f in g['rows']]; y = [mg for _, mg, _ in g['rows']]
            if len(set(x)) < 2: continue
            rho = spearman(x, y)
            if not math.isnan(rho): rs.append(rho)
        if len(rs) >= 5: print('  [%s] %-16s ρ %+.3f (%d 局)' % (cond_name, k, sum(rs) / len(rs), len(rs)))
# 留一局线性排序器(岭回归, 同局中心化)
import random
feat_keys = [k for k, (rho, n) in res.items() if n >= 10][:40]
def design(g):
    X = []; y = []
    for _, mg, f in g['rows']: X.append([float(f.get(k, 0)) for k in feat_keys]); y.append(mg)
    mx = [sum(col) / len(X) for col in zip(*X)]; my = sum(y) / len(y)
    return [[a - b for a, b in zip(row, mx)] for row in X], [v - my for v in y]
def ridge(X, y, lam=50.0):
    p = len(X[0]); XtX = [[sum(X[i][a] * X[i][b] for i in range(len(X))) + (lam if a == b else 0) for b in range(p)] for a in range(p)]; Xty = [sum(X[i][a] * y[i] for i in range(len(X))) for a in range(p)]
    # 高斯消元
    M = [row[:] + [Xty[i]] for i, row in enumerate(XtX)]
    for i in range(p):
        piv = max(range(i, p), key=lambda r_: abs(M[r_][i])); M[i], M[piv] = M[piv], M[i]
        if abs(M[i][i]) < 1e-12: continue
        for r_ in range(p):
            if r_ != i:
                fct = M[r_][i] / M[i][i]; M[r_] = [a - fct * b for a, b in zip(M[r_], M[i])]
    return [M[i][p] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(p)]
if feat_keys and len(games) >= 10:
    regrets = []; rhos = []; topwin = 0
    for i, g in enumerate(games):
        X = []; y = []
        for j, h in enumerate(games):
            if j == i: continue
            Xh, yh = design(h); X += Xh; y += yh
        w = ridge(X, y); Xg, yg = design(g); pred = [sum(a * b for a, b in zip(row, w)) for row in Xg]
        truth = [mg for _, mg, _ in g['rows']]; top = max(range(len(pred)), key=lambda t_: pred[t_]); regrets.append(max(truth) - truth[top]); topwin += int(truth[top] > 0); rhos.append(spearman(pred, truth))
    print('  留一局线性排序器(%d 特征): ρ均 %.3f, top-1 遗憾均 %+.0f, top-1 胜率 %.0f%%(基线实际胜 %d/%d)' % (len(feat_keys), sum(x for x in rhos if not math.isnan(x)) / max(1, sum(1 for x in rhos if not math.isnan(x))), sum(regrets) / len(regrets), 100 * topwin / len(games), sum(g['won'] for g in games), len(games)))
