# -*- coding: utf-8 -*-
# Track 2 v2 仪器(0914):T0=216/288 用状态键(tiles_nw+farmer)从【全部语料录带】取回可续接候选(不限家族), 与只用路线库比:J1 选与神谕的真值。
#   用法: T0=216 NC=200 python intent/j1_corpus_216.py
import os, sys, json, glob, random, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
K = int(os.environ.get('K', '3')); S = int(os.environ.get('S', '3')); T0 = int(os.environ.get('T0', '216')); NC = int(os.environ.get('NC', '200'))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
SKEYS = V.get('state_keys') or {}; TC = V.get('tape_cands') or {}; NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
RC = {rid: kglite.encode_tape(full_route(rid), 719, C) for rid in ROUTES}
STATES = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
BANK = {'%s_s%d' % (r['ep'], int(r['seat'])): (r.get('bank') or 0) for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
by_key = collections.defaultdict(list)
for k, v in STATES.items():
    s = v.get(str(T0))
    if s: by_key[s['tiles_nw'] + '|' + s['farmer']].append(k)
_cache = {}
def corpus_cands(key):
    keys = sorted(by_key.get(key, []), key=lambda k: -BANK.get(k, 0))[:NC]; out = {}
    for k in keys:
        if k not in _cache:
            p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % k
            _cache[k] = kglite.encode_tape(json.load(open(p))['tape'], 719, C) if os.path.exists(p) else None
        if _cache[k] is not None: out[('c', k)] = _cache[k]
    return out, len(by_key.get(key, []))
def rollout(S0, my, A, B, shops):
    kglite.set_shop_schedule(shops); L = kglite.Lite(1); L.set_flat(S0, 0)
    a, b = (A, B) if my == 0 else (B, A)
    m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0)
    return (m0 - m1) if my == 0 else (m1 - m0)
files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
agg = collections.Counter(); wins = collections.Counter(); n = 0; t_start = time.time()
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]['observation']; fs = farm_state(obs, my); mykey = fs['tiles_nw'] + '|' + fs['farmer']
    shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops']); table_pick = TABLE.get(tuple(shops_now[:2]), 0)
    rc = {('r', rid): RC[rid] for rid in ROUTES if (SKEYS.get(str(rid)) or {}).get(str(T0)) == mykey}
    cc, ncorp = corpus_cands(mykey)
    if ('r', table_pick) not in rc:
        print('%s 席%d 表路线与农场键不符(路线候选 %d, 语料候选 %d) 跳过' % (os.path.basename(fn)[:9], my, len(rc), len(cc))); continue
    S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private')); S_est = kglite.encode_state(obs, my, C, obs.get('private'))
    opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
    ids = [table_pick] + [int(c['id']) for c in TC.get('|'.join(shops_now[:2]), [])] + [0]; seen = []
    for i in ids:
        if i in ROUTES and i not in seen: seen.append(i)
    models = [RC[i] for i in seen[:K]]
    rng = random.Random(int(j['info']['seed'])); futures = [shops_now + [rng.choice(kglite.SHOPS) for _ in range(8 - len(shops_now))] for _ in range(S)]
    allc = dict(rc); allc.update(cc)
    truth = {k: rollout(S_true, my, A, opp_tape, true_shops) for k, A in allc.items()}
    est = {k: sum(rollout(S_est, my, A, B, sh) for B in models for sh in futures) / (len(models) * len(futures)) for k, A in allc.items()}
    j1_r = max(rc, key=est.get); j1_a = max(allc, key=est.get); or_r = max(rc, key=truth.get); or_a = max(allc, key=truth.get)
    vals = {'table': truth[('r', table_pick)], 'j1_r': truth[j1_r], 'j1_all': truth[j1_a], 'or_r': truth[or_r], 'or_all': truth[or_a]}
    for k, v in vals.items(): agg[k] += v; wins[k] += v > 0
    n += 1
    print('%s 席%d 路线候选 %2d 语料候选 %3d/%4d | 表 %+7.0f | J1@路线 %+7.0f | J1@全 %+7.0f (%s) | 神谕@路线 %+7.0f | 神谕@全 %+7.0f (%s)' % (os.path.basename(fn)[:9], my, len(rc), len(cc), ncorp, vals['table'], vals['j1_r'], vals['j1_all'], j1_a[1][:12] if j1_a[0] == 'c' else 'r%d' % j1_a[1], vals['or_r'], vals['or_all'], or_a[1][:12] if or_a[0] == 'c' else 'r%d' % or_a[1]), flush=True)
if n: print('%d 局 [%.0fs] T0=%d NC=%d: 真值均差 表 %+.0f | J1@路线 %+.0f | J1@全 %+.0f | 神谕@路线 %+.0f | 神谕@全 %+.0f ; 胜局 %s' % (n, time.time() - t_start, T0, NC, agg['table'] / n, agg['j1_r'] / n, agg['j1_all'] / n, agg['or_r'] / n, agg['or_all'] / n, dict(wins)))
