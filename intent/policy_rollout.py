# -*- coding: utf-8 -*-
# 判断层整体离线仪器(0914):从天梯回放 144 步真实状态起, 按线上同款决策(估计 = 库对手模型 + 镜像 private + 采样店序)逐段决策:
#   144 选路线(LOOKAHEAD=0 单层 / 1 两层:前 TOP 条路线各看它在 216 键下最佳续带的估计值)→ 真实对局推进(真对手录带 + 真店序, kagsim)→ 216/288/360 同键再选(路线 + 语料库)→ 终局真值。
#   报: 表路线整段 / 单层策略 / 两层策略 的真值均差与胜局。用法: LOOKAHEAD=1 TOP=5 K=3 S=3 python intent/policy_rollout.py
import os, sys, json, glob, random, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); LOOK = int(os.environ.get('LOOKAHEAD', '0')); TOP = int(os.environ.get('TOP', '5')); CAP = int(os.environ.get('CAP', '200'))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
SKEYS = {int(k): v for k, v in (V.get('state_keys') or {}).items()}; TC = V.get('tape_cands') or {}; NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); FROM = int(LIB['from'])
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
ACT = {rid: full_route(rid) for rid in ROUTES}; ENC = {rid: kglite.encode_tape(ACT[rid], 719, C) for rid in ROUTES}
META = {}
for i, (k, t) in enumerate(LIB['tapes'].items()):
    rid = 10000 + i; ACT[rid] = [PASS] * FROM + list(t['suffix']); META[rid] = {'keys': t['keys'], 'bank': t.get('bank') or 0, 'shops': t.get('shops') or []}; SKEYS[rid] = t['keys']
def enc(rid):
    if rid not in ENC: ENC[rid] = kglite.encode_tape(ACT[rid], 719, C)
    return ENC[rid]
def lib_models(shops_now):
    tp = TABLE.get(tuple(shops_now[:2]), 0); ids = [tp] + [int(c['id']) for c in TC.get('|'.join(shops_now[:2]), [])] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    return [enc(i) for i in seen[:K]], tp
def est_value(S_est, my, step, rid, models, futures):
    A = enc(rid); tot = 0.0; n = 0
    for B in models:
        for sh in futures:
            kglite.set_shop_schedule(sh); L = kglite.Lite(1); L.set_flat(S_est, 0)
            a, b = (A, B) if my == 0 else (B, A)
            m0, m1, _ = L.rollout(a[step * C['REC']:], b[step * C['REC']:], 719 - step); tot += (m0 - m1) if my == 0 else (m1 - m0); n += 1
    kglite.set_shop_schedule([]); return tot / n
def key_cands(step, mykey, shops_now, cur):
    rc = [rid for rid in ROUTES if (SKEYS.get(rid) or {}).get(str(step)) == mykey]
    cc = [rid for rid in META if (META[rid]['keys'] or {}).get(str(step)) == mykey]
    def score(rid):
        m = META[rid]; sh = m['shops']; pref = sum(1 for i in range(min(len(shops_now), len(sh))) if sh[i] == shops_now[i]); return (-pref, -m['bank'])
    cc.sort(key=score); out = [cur] + [r for r in rc if r != cur] + [r for r in cc if r != cur]
    return out[:CAP + 1] if cur in rc else out[:CAP + 1]
def play(g, my, rid, t0, t1, opp_T):
    for t in range(t0, t1):
        a = ACT[rid][t] if t < len(ACT[rid]) else PASS; b = opp_T[t] if t < len(opp_T) else PASS
        g.step(a, b) if my == 0 else g.step(b, a)
files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
agg = collections.Counter(); wins = collections.Counter(); n = 0; t_start = time.time()
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs144 = dict(st[144][my]['observation']); obs144.setdefault('step', 144); opp_priv = st[144][op]['observation'].get('private')
    true_shops = list(st[-1][my]['observation']['town']['unlocked_shops']); opp_T = [((st[t + 1][op].get('action')) or PASS) for t in range(719)]
    seed = int(j['info']['seed'])
    def run_policy(lookahead):
        # 决策 144
        shops_now = list(obs144['town']['unlocked_shops']); models, tp = lib_models(shops_now)
        rng = random.Random(seed); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
        S_est = kglite.encode_state(obs144, my, C, obs144.get('private'))
        v1 = {rid: est_value(S_est, my, 144, rid, models, futures) for rid in ROUTES}
        if lookahead:
            top = sorted(v1, key=v1.get, reverse=True)[:TOP]; v2 = {}
            for rid in top:
                k216 = (SKEYS.get(rid) or {}).get('216'); cands = key_cands(216, k216, shops_now, rid) if k216 else [rid]
                # 用 216 键候选在 144 状态下的估计(前 216 步与 rid 相同的动作由候选自带? 语料带前 216 步是 PASS ⇒ 拼成 rid[144:216] + cand[216:])
                best = v1[rid]
                for c in cands[:40]:
                    if c == rid: continue
                    if c not in ENC:
                        ACT[c] = ACT[c]; enc(c)
                    spliced = kglite.encode_tape(ACT[rid][:216] + ACT[c][216:], 719, C)
                    A = spliced; tot = 0.0; m_ = 0
                    for B in models:
                        for sh in futures:
                            kglite.set_shop_schedule(sh); L = kglite.Lite(1); L.set_flat(S_est, 0)
                            a, b = (A, B) if my == 0 else (B, A); m0, m1, _ = L.rollout(a[144 * C['REC']:], b[144 * C['REC']:], 719 - 144); tot += (m0 - m1) if my == 0 else (m1 - m0); m_ += 1
                    kglite.set_shop_schedule([]); best = max(best, tot / m_)
                v2[rid] = best
            pick = max(v2, key=v2.get)
        else: pick = max(v1, key=v1.get)
        # 真实推进 + 再选
        kagsim.set_shop_schedule(true_shops); g = kagsim.Game(seed); g.set_state(obs144, my, seed, opp_priv); cur = pick; seq = [pick]
        for b0, b1 in ((144, 216), (216, 288), (288, 360), (360, 719)):
            play(g, my, cur, b0, b1, opp_T)
            if b1 >= 719: break
            o = g.observe(my); fs = farm_state(o, my); mykey = fs['tiles_nw'] + '|' + fs['farmer']; shops_now = list(o['town']['unlocked_shops'])
            cands = key_cands(b1, mykey, shops_now, cur)
            if len(cands) >= 2 and cur in cands:
                models, _ = lib_models(shops_now); rng = random.Random(seed + b1); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
                S_est = kglite.encode_state(o, my, C, o.get('private'))
                vals = {c: est_value(S_est, my, b1, c, models, futures) for c in cands}
                cur = max(vals, key=vals.get); seq.append(cur)
        f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
        return f[my]['money'] - f[op]['money'], seq
    # 表路线整段真值
    kagsim.set_shop_schedule(true_shops); g = kagsim.Game(seed); g.set_state(obs144, my, seed, opp_priv); tp = TABLE.get(tuple(obs144['town']['unlocked_shops'][:2]), 0); play(g, my, tp, 144, 719, opp_T); f = g.observe(0)['farms']; v_table = f[my]['money'] - f[op]['money']; kagsim.set_shop_schedule([])
    v_p0, seq0 = run_policy(0); v_p1, seq1 = run_policy(1) if LOOK else (None, None)
    agg['table'] += v_table; agg['p0'] += v_p0; wins['table'] += v_table > 0; wins['p0'] += v_p0 > 0
    if LOOK: agg['p1'] += v_p1; wins['p1'] += v_p1 > 0
    n += 1
    print('%s 席%d | 表 %+7.0f | 单层策略 %+7.0f %s | 两层策略 %s' % (os.path.basename(fn)[:9], my, v_table, v_p0, seq0, ('%+7.0f %s' % (v_p1, seq1)) if LOOK else '-'), flush=True)
print('%d 局 [%.0fs]: 真值均差 表 %+.0f 胜 %d | 单层策略 %+.0f 胜 %d | 两层策略 %s' % (n, time.time() - t_start, agg['table'] / n, wins['table'], agg['p0'] / n, wins['p0'], ('%+.0f 胜 %d' % (agg['p1'] / n, wins['p1'])) if LOOK else '-'))
