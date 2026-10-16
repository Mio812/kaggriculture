# -*- coding: utf-8 -*-
# J1 离线仪器(0914):d6 h0(step 144)用精确引擎 rollout 选续带 vs 现役店序表, 在我方天梯回放上比「真实终局钱差」。
#   每局: 真值状态 = 回放 step144 观测(双方 private 真值);估计状态 = 我方 private 精确 + 对手 private 按 OPP_PRIV(1 真值 / mirror 用我方的 / 0 空);
#   候选 = v3 路线 64 条(血统, 144 步状态同构);
#   估计值(线上可得) = 对手模型 × K(OPP_MODEL=corpus: 状态哈希匹配语料同族录带;lib: 表路线 + tape_cands 同店对候选 + 路线 0)× 未来店序采样 × S 的 rollout 均值;
#   真值(离线)= 真对手录带 + 真店序(set_shop_schedule)+ 真值状态下的 rollout;
#   报: 表选 / J1 选 / 神谕最优 的真值均值, 与 J1 排序质量。
#   用法: KG_CAPI_SO=... OPP_MODEL=lib OPP_PRIV=mirror K=3 S=3 python intent/j1_search.py
import os, sys, json, glob, random, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
lib, C = kglite.load(); assert lib
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); T0 = int(os.environ.get('T0', '144'))
OPP_PRIV = os.environ.get('OPP_PRIV', 'mirror'); OPP_MODEL = os.environ.get('OPP_MODEL', 'lib')
V3 = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); SKEYS = V3.get('state_keys') or {}; ROUTES = {int(k): v for k, v in V3['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V3['table'].items()}
TC = V3.get('tape_cands') or {}; NOSW = set(V3.get('noswitch') or []); END_STEP = int(V3.get('endgame_step', 648)); END_ROUTE = int(V3.get('endgame_route', 2))


def full_route(rid):
    """现役 agent 的实际动作序列: 路线 rid 到 END_STEP 后切 END_ROUTE(除非 noswitch/番茄变体)"""
    T = ROUTES[rid]
    if rid in NOSW or rid >= 13: return T
    return T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]


CAND = {rid: kglite.encode_tape(full_route(rid), 719, C) for rid in ROUTES}
STATES = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
CT = json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json')); SHOPS_OF = {(str(r['ep']), int(r['seat'])): r['shops'] for r in CT}
by_hash = collections.defaultdict(list)
for k, v in STATES.items():
    s = v.get(str(T0))
    if s: by_hash[(s['tiles_nw'], s['farmer'])].append(k)
_tape_cache = {}


def load_tape(key):
    if key not in _tape_cache:
        p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % key
        _tape_cache[key] = json.load(open(p))['tape'] if os.path.exists(p) else None
    return _tape_cache[key]


def opp_models_corpus(obs, op_seat, shops_now):
    st = farm_state(obs, op_seat); keys = by_hash.get((st['tiles_nw'], st['farmer']), [])
    scored = []
    for k in keys:
        ep, seat = k.rsplit('_s', 1); sh = SHOPS_OF.get((ep, int(seat))) or []
        pref = sum(1 for i in range(min(len(shops_now), len(sh))) if sh[i] == shops_now[i])
        scored.append((-pref, k))
    scored.sort(); out = []
    for _, k in scored:
        T = load_tape(k)
        if T and len(T) >= 719: out.append(kglite.encode_tape(T, 719, C))
        if len(out) >= K: break
    return out, len(keys)


def opp_models_lib(shops_now, table_pick):
    pair = '|'.join(shops_now[:2]); ids = [table_pick] + [int(c['id']) for c in TC.get(pair, [])] + [0]
    seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    return [CAND[i] for i in seen[:K]], len(seen)


def rollout(S0, my, A, B, shops, seed_hint=0):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, seed_hint)
    a, b = (A, B) if my == 0 else (B, A)
    m0, m1, n = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0)
    return (m0 - m1) if my == 0 else (m1 - m0)


if __name__ == '__main__':
    files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
    rows = []; t_start = time.time()
    for fn in files:
        j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
        my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
        obs = st[T0][my]['observation']; opp_priv_true = st[T0][op]['observation'].get('private')
        S_true = kglite.encode_state(obs, my, C, opp_priv_true)
        S_est = kglite.encode_state(obs, my, C, opp_priv_true if OPP_PRIV == '1' else (obs.get('private') if OPP_PRIV == 'mirror' else None))
        shops_now = list(((obs.get('town') or {}).get('unlocked_shops')) or []); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops'])
        PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
        opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
        table_pick = TABLE.get(tuple(shops_now[:2]), 0)
        if T0 > 144:
            mykey = farm_state(obs, my)['tiles_nw'] + '|' + farm_state(obs, my)['farmer']
            cands = [rid for rid in ROUTES if (SKEYS.get(str(rid)) or {}).get(str(T0)) == mykey]
            if table_pick not in cands or len(cands) < 2:
                print('%s 席%d T0=%d: 表路线不在同键候选内或候选<2(候选 %d) 跳过' % (os.path.basename(fn)[:9], my, T0, len(cands))); continue
        else: cands = list(ROUTES)
        truth = {rid: rollout(S_true, my, CAND[rid], opp_tape, true_shops) for rid in cands}
        if OPP_MODEL == 'lib': models, nkeys = opp_models_lib(shops_now, table_pick)
        elif OPP_MODEL == 'key':
            ok = farm_state(obs, op)['tiles_nw'] + '|' + farm_state(obs, op)['farmer']
            km = [rid for rid in ROUTES if (SKEYS.get(str(rid)) or {}).get(str(T0)) == ok]
            if T0 > 144 and km: models, nkeys = [CAND[r] for r in km[:K]], len(km)
            else: models, nkeys = opp_models_lib(shops_now, table_pick)
        else: models, nkeys = opp_models_corpus(obs, op, shops_now)
        if not models: models = [opp_tape]; model_kind = 'oracle-fallback'
        else: model_kind = '%s%d/%d' % (OPP_MODEL, len(models), nkeys)
        rng = random.Random(int(j['info']['seed']))
        futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
        est = {}
        for rid in cands:
            vals = [rollout(S_est, my, CAND[rid], B, sh) for B in models for sh in futures]
            est[rid] = sum(vals) / len(vals)
        j1_pick = max(est, key=est.get); oracle = max(truth, key=truth.get)
        rk = sorted(truth, key=truth.get, reverse=True).index(j1_pick) + 1; ncand = len(cands)
        real = st[-1][my]['reward'] - st[-1][op]['reward']
        rows.append((os.path.basename(fn)[:9], my, real, truth[table_pick], truth[j1_pick], truth[oracle], table_pick, j1_pick, oracle, rk, model_kind + ' cand%d' % ncand))
        print('%s 席%d 实际 %+7.0f | 表选 r%-2d %+7.0f | J1 选 r%-2d %+7.0f (真值名次 %2d/64) | 神谕 r%-2d %+7.0f | 对手模型 %s' % (rows[-1][0], my, real, table_pick, truth[table_pick], j1_pick, truth[j1_pick], rk, oracle, truth[oracle], model_kind), flush=True)
    n = len(rows)
    print('\n%d 局 [%.0fs] OPP_MODEL=%s OPP_PRIV=%s K=%d S=%d: 真值均差  表选 %+.0f | J1 选 %+.0f | 神谕 %+.0f | 实际 %+.0f;  J1 选真值名次均 %.1f/64;  表选=神谕 %d 局, J1=神谕 %d 局' % (
        n, time.time() - t_start, OPP_MODEL, OPP_PRIV, K, S, sum(r[3] for r in rows) / n, sum(r[4] for r in rows) / n, sum(r[5] for r in rows) / n, sum(r[2] for r in rows) / n, sum(r[9] for r in rows) / n, sum(1 for r in rows if r[6] == r[8]), sum(1 for r in rows if r[7] == r[8])))
    print('胜局(真值>0): 表选 %d | J1 %d | 神谕 %d | 实际 %d' % (sum(1 for r in rows if r[3] > 0), sum(1 for r in rows if r[4] > 0), sum(1 for r in rows if r[5] > 0), sum(1 for r in rows if r[2] > 0)))
