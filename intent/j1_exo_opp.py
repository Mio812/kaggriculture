# -*- coding: utf-8 -*-
# 意识② 落地仪器(0914):对手模型 = 学出来的外生供给流(岭回归, 只用可见特征:对手农场 + 店序 + 意识①反推的已卖), 注入引擎;
#   对手钱估计 = 现钱 + 注入成交收入(引擎按当时价累计)− 预测未来支出。与库模型(店序表路线)比 J1 选择质量与估计误差。
#   用法: T0=216 K=3 S=3 python intent/j1_exo_opp.py
import os, sys, json, glob, random, collections, time, array
import numpy as np
from sklearn.linear_model import Ridge
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state; import opp_supply_infer as OSI
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); T0 = int(os.environ.get('T0', '216')); DAY = T0 // 24
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
SKEYS = V.get('state_keys') or {}; TC = V.get('tape_cands') or {}; NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); FROM = int(LIB['from'])
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
ENC = {('r', rid): kglite.encode_tape(full_route(rid), 719, C) for rid in ROUTES}
for k, t in LIB['tapes'].items(): ENC[('c', k)] = kglite.encode_tape([PASS] * FROM + list(t['suffix']), 719, C)
PASS_TAPE = kglite.encode_tape([PASS] * 719, 719, C)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
FUT = {}
for rid in ROUTES:
    g = kagsim.Game(1000003); T = full_route(rid); s0 = None
    for t in range(719):
        if t == T0: s0 = dict(g.telemetry(0)['sold_by_item'])
        g.step(T[t], PASS)
    s1 = g.telemetry(0)['sold_by_item']; FUT[('r', rid)] = np.array([s1[it] - s0[it] for it in ITEMS], dtype=float)
# ---- 训练可见特征的岭回归(窗口 × 品 + 未来支出)
rows = [r for r in json.load(open('/mnt/d/kaggle/data/index/supply_dataset_0914.json')) if r['day'] == DAY]
WIN = sorted([k for k in rows[0]['future'] if k != 'end'], key=lambda k: int(k[1:])) + ['end']
def vis_feat(ff, shops, sold):
    cnt = [sum(1 for s in shops if s == k) for k in SHOPS]
    return [ff['crop_' + k] for k in ITEMS[:5]] + [ff['anim_' + k] for k in ('GOOSE', 'COW', 'SHEEP')] + [ff['empty'], ff['quads'], ff['units'], ff['money'] / 1000.0] + cnt + [sold[it] for it in ITEMS]
X = np.array([vis_feat(r['feat'], r['shops'], r['sold_sofar']) for r in rows]); mu = X.mean(0); sd = X.std(0) + 1e-9; Xs = (X - mu) / sd
MODELS = {}
for w in WIN:
    for it in ITEMS: MODELS[(w, it)] = Ridge(alpha=3.0).fit(Xs, np.array([r['future'][w][it] for r in rows]))
MODELS['spend'] = Ridge(alpha=3.0).fit(Xs, np.array([r['spend_future'] for r in rows]))
WIN_DAYS = {}
prev = DAY
for w in WIN:
    d2 = 30 if w == 'end' else int(w[1:]); WIN_DAYS[w] = list(range(prev, d2)); prev = d2
DSROW = {r['key']: r for r in rows}
for k in LIB['tapes']:
    if k in DSROW: FUT[('c', k)] = np.array([DSROW[k]['future']['end'][it] for it in ITEMS], dtype=float)
print('模型就绪 day %d 窗口 %s 样本 %d' % (DAY, {w: WIN_DAYS[w] for w in WIN}, len(rows)))


def feats_from_obs(o, s, sold):
    f = o['farms'][s]; c = collections.Counter(); a = collections.Counter(); empty = 0
    for row in f['tiles']:
        for x in row:
            if x is None: empty += 1
            elif isinstance(x, dict):
                if x.get('crop'): c[x['crop']] += 1
                elif x.get('animal'): a[x['animal']] += 1
    ff = {'crop_' + k: c.get(k, 0) for k in ITEMS[:5]} | {'anim_' + k: a.get(k, 0) for k in ('GOOSE', 'COW', 'SHEEP')} | {'empty': empty, 'quads': len(f.get('unlocked_quadrants') or []), 'units': 1 + len(f.get('hands') or []), 'money': f['money']}
    return vis_feat(ff, list(o['town']['unlocked_shops']), sold)


def exo_stream(x):
    xs = (np.array(x) - mu) / sd; deltas = array.array('i', bytes(4 * 9 * (719 - T0)))
    for w in WIN:
        days = WIN_DAYS[w]
        for i, it in enumerate(ITEMS):
            q = max(0.0, float(MODELS[(w, it)].predict([xs])[0])); per = q / max(1, len(days))
            acc = 0.0
            for d in days:
                acc += per; n = int(acc); acc -= n
                t = d * 24 + 1
                if T0 <= t < 719: deltas[(t - T0) * 9 + i] += n
    return deltas, float(MODELS['spend'].predict([xs])[0])


def rollout_exo(S0, my, A, shops, deltas, opp_money, spend_pred):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, 0); L.set_exo(deltas, T0, 719 - T0)
    a, b = (A, PASS_TAPE) if my == 0 else (PASS_TAPE, A)
    m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0); rev, sp = L.exo_stats(); L.clear_exo(); kglite.set_shop_schedule([])
    mine = m0 if my == 0 else m1
    return mine - (opp_money + rev - spend_pred)


def rollout(S0, my, A, B, shops):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, 0)
    a, b = (A, B) if my == 0 else (B, A)
    m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0); kglite.set_shop_schedule([])
    return (m0 - m1) if my == 0 else (m1 - m0)


files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
agg = collections.Counter(); wins = collections.Counter(); err = collections.Counter(); n = 0; t_start = time.time()
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]['observation']; fs = farm_state(obs, my); mykey = fs['tiles_nw'] + '|' + fs['farmer']
    shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops']); table_pick = TABLE.get(tuple(shops_now[:2]), 0)
    cands = {('r', rid): ENC[('r', rid)] for rid in ROUTES if (SKEYS.get(str(rid)) or {}).get(str(T0)) == mykey}
    for k in LIB['by_key'].get(str(T0), {}).get(mykey, [])[:60]:
        if ('c', k) in ENC: cands[('c', k)] = ENC[('c', k)]
    if ('r', table_pick) not in cands: print('%s 跳过' % os.path.basename(fn)[:9]); continue
    S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private')); S_est = kglite.encode_state(obs, my, C, obs.get('private'))
    opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
    sup = collections.Counter()
    for (t, it, est, true) in OSI.infer(st[:T0 + 2], my): sup[it] += est
    x = feats_from_obs(obs, op, {it: max(0, sup[it]) for it in ITEMS}); deltas, spend_pred = exo_stream(x); opp_money = obs['farms'][op]['money']
    ids = [table_pick] + [int(c['id']) for c in TC.get('|'.join(shops_now[:2]), [])] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    models_lib = [ENC[('r', i)] for i in seen[:K]]
    rng = random.Random(int(j['info']['seed'])); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
    truth = {k: rollout(S_true, my, A, opp_tape, true_shops) for k, A in cands.items()}
    est_lib = {k: sum(rollout(S_est, my, A, B, sh) for B in models_lib for sh in futures) / (K * S) for k, A in cands.items()}
    xs_q = (np.array(x) - mu) / sd; pred_end = np.array([max(0.0, float(MODELS[('end', it)].predict([xs_q])[0])) for it in ITEMS])
    dist = sorted(((float(np.sqrt(((FUT[k] - pred_end) ** 2 / (pred_end + 20.0)).sum())), k) for k in FUT), key=lambda z: z[0])
    models_pm = [ENC[k] for _, k in dist[:K]]
    est_exo = {k: sum(rollout(S_est, my, A, B, sh) for B in models_pm for sh in futures) / (K * S) for k, A in cands.items()}
    p_lib = max(cands, key=est_lib.get); p_exo = max(cands, key=est_exo.get); orc = max(cands, key=truth.get)
    e_lib = sum(abs(est_lib[k] - truth[k]) for k in cands) / len(cands); e_exo = sum(abs(est_exo[k] - truth[k]) for k in cands) / len(cands)
    # 排序质量:估计前 3 的真值均
    top_lib = sum(truth[k] for k in sorted(cands, key=est_lib.get, reverse=True)[:3]) / 3; top_exo = sum(truth[k] for k in sorted(cands, key=est_exo.get, reverse=True)[:3]) / 3
    vals = {'table': truth[('r', table_pick)], 'lib': truth[p_lib], 'exo': truth[p_exo], 'oracle': truth[orc], 'top3_lib': top_lib, 'top3_exo': top_exo}
    for k2, v in vals.items(): agg[k2] += v; wins[k2] += v > 0
    err['lib'] += e_lib; err['exo'] += e_exo; n += 1
    print('%s 席%d 候选 %2d | 表 %+7.0f | lib 选 %+7.0f | pm 选 %+7.0f | 神谕 %+7.0f | MAE lib %6.0f pm %6.0f | 前3真值 lib %+7.0f pm %+7.0f' % (os.path.basename(fn)[:9], my, len(cands), vals['table'], vals['lib'], vals['exo'], vals['oracle'], e_lib, e_exo, top_lib, top_exo), flush=True)
if n: print('%d 局 [%.0fs] T0=%d: 真值均差 表 %+.0f | lib 选 %+.0f | pm 选 %+.0f | 神谕 %+.0f ; 前3均 lib %+.0f pm %+.0f ; 胜 lib %d pm %d ; MAE lib %.0f pm %.0f' % (n, time.time() - t_start, T0, agg['table'] / n, agg['lib'] / n, agg['exo'] / n, agg['oracle'] / n, agg['top3_lib'] / n, agg['top3_exo'] / n, wins['lib'], wins['exo'], err['lib'] / n, err['exo'] / n))
