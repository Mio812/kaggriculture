# -*- coding: utf-8 -*-
# Track 2 v1 仪器(0914):候选库扩到语料同族录带(k6 = 我方族, ≥2600 分, 144 步状态同构)后, J1 在 step 144 的选择质量与神谕变化。
#   与 j1_search 同口径(真值 = 真对手 + 真店序 + 真 private;估计 = lib 对手模型 + 镜像 private + 采样店序), 候选 = v3 64 条 + 语料族带 ≤ NC 条(按 bank 降序)。
#   用法: NC=200 python intent/j1_corpus_cands.py
import os, sys, json, glob, random, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); T0 = 144; NC = int(os.environ.get('NC', '200')); OURK6 = '0a1e6d97'
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
TC = V.get('tape_cands') or {}; NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
CAND = {('r', rid): kglite.encode_tape(full_route(rid), 719, C) for rid in ROUTES}
rows_ct = [r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json')) if r['k6'] == OURK6 and r.get('bank')]
rows_ct.sort(key=lambda r: -r['bank'])
CSHOPS = {}
t0 = time.time(); n_added = 0
for r in rows_ct:
    if n_added >= NC: break
    key = '%s_s%d' % (r['ep'], int(r['seat'])); p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % key
    if not os.path.exists(p): continue
    T = json.load(open(p))['tape']
    if len(T) < 719: continue
    CAND[('c', key)] = kglite.encode_tape(T, 719, C); CSHOPS[('c', key)] = r['shops']; n_added += 1
print('候选: 路线 %d + 语料族带 %d [%.0fs]' % (len(ROUTES), n_added, time.time() - t0))


def rollout(S0, my, A, B, shops):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, 0)
    a, b = (A, B) if my == 0 else (B, A)
    m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0)
    return (m0 - m1) if my == 0 else (m1 - m0)


files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
agg = {'table': 0.0, 'j1_64': 0.0, 'j1_all': 0.0, 'or_64': 0.0, 'or_all': 0.0}; wins = {k: 0 for k in agg}; n = 0; t_start = time.time()
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]['observation']; S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private')); S_est = kglite.encode_state(obs, my, C, obs.get('private'))
    shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops'])
    opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
    table_pick = TABLE.get(tuple(shops_now[:2]), 0)
    ids = [table_pick] + [int(c['id']) for c in TC.get('|'.join(shops_now[:2]), [])] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    models = [CAND[('r', i)] for i in seen[:K]]
    rng = random.Random(int(j['info']['seed'])); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
    truth = {k: rollout(S_true, my, A, opp_tape, true_shops) for k, A in CAND.items()}
    est = {k: sum(rollout(S_est, my, A, B, sh) for B in models for sh in futures) / (len(models) * len(futures)) for k, A in CAND.items()}
    r64 = [k for k in CAND if k[0] == 'r']
    j1_64 = max(r64, key=est.get); j1_all = max(CAND, key=est.get); or_64 = max(r64, key=truth.get); or_all = max(CAND, key=truth.get)
    vals = {'table': truth[('r', table_pick)], 'j1_64': truth[j1_64], 'j1_all': truth[j1_all], 'or_64': truth[or_64], 'or_all': truth[or_all]}
    for k, v in vals.items(): agg[k] += v; wins[k] += v > 0
    n += 1
    print('%s 席%d | 表 %+7.0f | J1@64 %+7.0f | J1@全 %+7.0f (%s) | 神谕@64 %+7.0f | 神谕@全 %+7.0f (%s)' % (os.path.basename(fn)[:9], my, vals['table'], vals['j1_64'], vals['j1_all'], j1_all[1] if j1_all[0] == 'c' else 'r%d' % j1_all[1], vals['or_64'], vals['or_all'], or_all[1] if or_all[0] == 'c' else 'r%d' % or_all[1]), flush=True)
print('%d 局 [%.0fs] NC=%d: 真值均差 表 %+.0f | J1@64 %+.0f | J1@全 %+.0f | 神谕@64 %+.0f | 神谕@全 %+.0f ; 胜局 %s' % (n, time.time() - t_start, n_added, agg['table'] / n, agg['j1_64'] / n, agg['j1_all'] / n, agg['or_64'] / n, agg['or_all'] / n, {k: wins[k] for k in wins}))
