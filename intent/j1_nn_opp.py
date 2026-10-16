# -*- coding: utf-8 -*-
# 意识②仪器(0914):对手模型改为「按对手已观测的供给 + 可见农场特征, 在可装包录带(64 路线 + 370 语料带)里取最近邻 K 条」, 与库模型(店序表)比 J1 估计质量。
#   对手已卖(按品)= 意识①反推(我方观测单方重放);农场特征 = 可见 farms[op] 的作物格/畜/单位/象限。
#   用法: T0=216 K=3 S=3 python intent/j1_nn_opp.py
import os, sys, json, glob, random, collections, time, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state; import opp_supply_infer as OSI
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); T0 = int(os.environ.get('T0', '216'))
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']; FIT = ['CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
SKEYS = V.get('state_keys') or {}; TC = V.get('tape_cands') or {}; NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json'))
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
# 可装包录带: 路线(整局) + 语料带(整带从 tapes_all 取, 便于当对手从 T0 起播)
SHIP = {}
for rid in ROUTES: SHIP[('r', rid)] = full_route(rid)
for k in LIB['tapes']:
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % k
    if os.path.exists(p): SHIP[('c', k)] = json.load(open(p))['tape']
ENC = {k: kglite.encode_tape(T, 719, C) for k, T in SHIP.items()}
# 特征表: 每条可装包录带在 T0 的 (农场特征, 已卖 by item) —— 单机对 PASS 重放到 T0(店序用语料自带; 路线无店序则默认)
DS = {r['key']: r for r in json.load(open('/mnt/d/kaggle/data/index/supply_dataset_0914.json')) if r['day'] == T0 // 24}
def feats_from_obs(o, s):
    f = o['farms'][s]; c = collections.Counter(); a = collections.Counter()
    for row in f['tiles']:
        for x in row:
            if isinstance(x, dict):
                if x.get('crop'): c[x['crop']] += 1
                elif x.get('animal'): a[x['animal']] += 1
    return [c.get(k, 0) for k in ITEMS[:5]] + [a.get(k, 0) for k in ('GOOSE', 'COW', 'SHEEP')] + [1 + len(f.get('hands') or []), len(f.get('unlocked_quadrants') or [])]
FEAT = {}
for key, T in SHIP.items():
    if key[0] == 'c' and key[1] in DS:
        r = DS[key[1]]; ff = r['feat']
        FEAT[key] = [ff['crop_' + k] for k in ITEMS[:5]] + [ff['anim_' + k] for k in ('GOOSE', 'COW', 'SHEEP')] + [ff['units'], ff['quads']] + [r['sold_sofar'][it] for it in FIT]
    else:
        g = kagsim.Game(1000003)
        for t in range(T0): g.step(T[t], PASS)
        o = g.observe(0); tel = g.telemetry(0)
        FEAT[key] = feats_from_obs(o, 0) + [tel['sold_by_item'].get(it, 0) for it in FIT]
dim = len(next(iter(FEAT.values()))); mu = [sum(v[i] for v in FEAT.values()) / len(FEAT) for i in range(dim)]; sd = [max(1.0, math.sqrt(sum((v[i] - mu[i]) ** 2 for v in FEAT.values()) / len(FEAT))) for i in range(dim)]
def nn(q, k):
    d = sorted(((sum(((v[i] - q[i]) / sd[i]) ** 2 for i in range(dim)), key) for key, v in FEAT.items()))
    return [key for _, key in d[:k]]
def rollout(S0, my, A, B, shops):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, 0)
    a, b = (A, B) if my == 0 else (B, A)
    m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0)
    return (m0 - m1) if my == 0 else (m1 - m0)
files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
agg = collections.Counter(); wins = collections.Counter(); n = 0; t_start = time.time(); err = collections.Counter()
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]['observation']; fs = farm_state(obs, my); mykey = fs['tiles_nw'] + '|' + fs['farmer']
    shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops']); table_pick = TABLE.get(tuple(shops_now[:2]), 0)
    cands = {('r', rid): ENC[('r', rid)] for rid in ROUTES if (SKEYS.get(str(rid)) or {}).get(str(T0)) == mykey}
    for k in LIB['by_key'].get(str(T0), {}).get(mykey, []):
        if ('c', k) in ENC: cands[('c', k)] = ENC[('c', k)]
    if ('r', table_pick) not in cands: print('%s 跳过(表路线不在候选)' % os.path.basename(fn)[:9]); continue
    S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private')); S_est = kglite.encode_state(obs, my, C, obs.get('private'))
    opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
    # 意识①: 对手到 T0 为止的已卖(净供给, 只取 FIT 品)
    sup = collections.Counter()
    for (t, it, est, true) in OSI.infer(st[:T0 + 2], my): sup[it] += est
    q = feats_from_obs(obs, op) + [max(0, sup[it]) for it in FIT]
    nn_keys = nn(q, K); models_nn = [ENC[k] for k in nn_keys]
    ids = [table_pick] + [int(c['id']) for c in TC.get('|'.join(shops_now[:2]), [])] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    models_lib = [ENC[('r', i)] for i in seen[:K]]
    rng = random.Random(int(j['info']['seed'])); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
    truth = {k: rollout(S_true, my, A, opp_tape, true_shops) for k, A in cands.items()}
    est_lib = {k: sum(rollout(S_est, my, A, B, sh) for B in models_lib for sh in futures) / (K * S) for k, A in cands.items()}
    est_nn = {k: sum(rollout(S_est, my, A, B, sh) for B in models_nn for sh in futures) / (len(models_nn) * S) for k, A in cands.items()}
    p_lib = max(cands, key=est_lib.get); p_nn = max(cands, key=est_nn.get); orc = max(cands, key=truth.get)
    # 估计误差(对同一候选集, 估计值与真值的 MAE)
    err['lib'] += sum(abs(est_lib[k] - truth[k]) for k in cands) / len(cands); err['nn'] += sum(abs(est_nn[k] - truth[k]) for k in cands) / len(cands)
    vals = {'table': truth[('r', table_pick)], 'lib': truth[p_lib], 'nn': truth[p_nn], 'oracle': truth[orc]}
    for k2, v in vals.items(): agg[k2] += v; wins[k2] += v > 0
    n += 1
    print('%s 席%d 候选 %2d | 表 %+7.0f | lib 选 %+7.0f | nn 选 %+7.0f (%s) | 神谕 %+7.0f | 估计 MAE lib %.0f nn %.0f' % (os.path.basename(fn)[:9], my, len(cands), vals['table'], vals['lib'], vals['nn'], ','.join(k[1] if k[0] == 'c' else 'r%d' % k[1] for k in nn_keys)[:40], vals['oracle'], sum(abs(est_lib[k] - truth[k]) for k in cands) / len(cands), sum(abs(est_nn[k] - truth[k]) for k in cands) / len(cands)), flush=True)
if n: print('%d 局 [%.0fs] T0=%d: 真值均差 表 %+.0f | lib 选 %+.0f | nn 选 %+.0f | 神谕 %+.0f ; 胜 %s ; 估计 MAE lib %.0f nn %.0f' % (n, time.time() - t_start, T0, agg['table'] / n, agg['lib'] / n, agg['nn'] / n, agg['oracle'] / n, dict(wins), err['lib'] / n, err['nn'] / n))
