# -*- coding: utf-8 -*-
# d9(216 步)再选的判断质量审计(0915):在真局回放的 216 步状态上, 用线上同样的 rollout 决策(候选 = 同严键的路线 + 语料续带)但可换配置
#   —— 对手模型(table: 表路线 K 条 / pop: 与对手 216 步农场同键的语料带 K 条)、未来店序样本数 S、目标(margin/win)、对手私有状态(0 未知=线上 / 1 真值)——
#   给出每种配置的选择及其【真实】差额(对对手真录带 + 真店序重放)与在候选中的名次。用法: python intent/j1c_policy_audit.py <replay.json> [my_seat]
import os, sys, json, array, hashlib, zlib, base64, random
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; T0 = int(os.environ.get('T0', '216')); REC = C['REC']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2)); SK = V.get('state_keys') or {}
D6 = json.load(open('/mnt/d/kaggle/data/index/d6_table_0915_routes_only.json'))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); TAPES = LIB['tapes']; BY_KEY = LIB['by_key']; LIB_FROM = int(LIB['from'])
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']


def _cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'), x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))


def state_key(obs, seat):
    f = obs['farms'][seat]; h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
    return h([[_cell(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])


def full_route(rid): return ROUTES[rid] if (rid in NOSW or rid >= 13) else ROUTES[rid][:ES] + ROUTES[ER][ES:]
def tape_suffix(tid, t0):
    tp = TAPES[tid]; suf = tp['suffix']
    if isinstance(suf, str): suf = json.loads(zlib.decompress(base64.b64decode(suf)))
    return suf[t0 - int(tp.get('from', LIB_FROM)):]


rp = sys.argv[1]; J = json.load(open(rp)); ST = J['steps']; seed = int(J['info']['seed']); names = J['info'].get('TeamNames') or ['?', '?']
my = int(sys.argv[2]) if len(sys.argv) > 2 else (1 if 'Mio' in str(names[1]) else 0); op = 1 - my
def acts_of(s): return [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
MYA, OPA = acts_of(my), acts_of(op)
g = kagsim.Game(seed); obs_my = obs_op = None
for t in range(719):
    if t == T0: obs_my = g.observe(my); obs_op = g.observe(op)
    g.step(*((MYA[t], OPA[t]) if my == 0 else (OPA[t], MYA[t])))
shops = list(g.observe(0)['town']['unlocked_shops']); OPP_REC = kglite.encode_tape(OPA, 719, C)
mykey = state_key(obs_my, my); opkey = state_key(obs_op, op); known = list(((obs_my.get('town') or {}).get('unlocked_shops')) or [])
print('%s: %s(席%d) vs %s | 店序 %s | 216 步已知 %d 家 | 我键 %s 对手键 %s' % (os.path.basename(rp), names[my], my, names[op], [s[:5] for s in shops], len(known), mykey[:10], opkey[:10]))


def play_true(my_tape):
    kglite.set_shop_schedule(shops); L = kglite.Lite(seed); R = kglite.encode_tape(my_tape, 719, C)
    for t in range(719):
        a = array.array('i', R[t * REC:(t + 1) * REC]); b = array.array('i', OPP_REC[t * REC:(t + 1) * REC])
        L.step_rec(a, b) if my == 0 else L.step_rec(b, a)
    m = (L.money(0), L.money(1)); kglite.set_shop_schedule([]); return m[my] - m[op]


# 候选(线上同法: 严键)
cands = []
for rid in sorted(ROUTES):
    rk = (SK.get(str(rid)) or {}).get(str(T0))
    if rk == mykey: cands.append(('route%d' % rid, full_route(rid)[T0:]))
for tid in (BY_KEY.get(str(T0)) or {}).get(mykey, []): cands.append(('corpus:' + tid, tape_suffix(tid, T0)))
if len(cands) < 2: print('  候选 %d, 略过' % len(cands)); sys.exit(0)
truth = {}; enc = {}
for name, suf in cands:
    tape = MYA[:T0] + list(suf)[:719 - T0]
    while len(tape) < 719: tape.append(PASS)
    truth[name] = play_true(tape); enc[name] = kglite.encode_tape(tape, 719, C)
order = sorted(truth, key=lambda k: -truth[k]); rank = {k: i + 1 for i, k in enumerate(order)}
print('  候选 %d | 真实最优 %s %+.0f | 能赢 %d' % (len(cands), order[0][:24], truth[order[0]], sum(1 for v in truth.values() if v > 0)))
# 对手模型
prefix = '%s|%s' % (shops[0], shops[1]); table_models = [('route%d' % r, kglite.encode_tape(full_route(int(r)), 719, C)) for r in D6['best'].get(prefix, [0, 1, 2])[:3]]
pop_ids = [tid for tid in (BY_KEY.get(str(T0)) or {}).get(opkey, [])]
pop_ids = sorted(pop_ids, key=lambda t: -(TAPES[t].get('bank') or 0))
pop_models = [(tid, kglite.encode_tape([PASS] * T0 + list(tape_suffix(tid, T0))[:719 - T0], 719, C)) for tid in pop_ids[:8]]
for rid in sorted(ROUTES):
    if len(pop_models) >= 8: break
    if (SK.get(str(rid)) or {}).get(str(T0)) == opkey: pop_models.append(('route%d' % rid, kglite.encode_tape(full_route(rid), 719, C)))
print('  对手模型: table %s | pop(同对手键) %d 条 %s' % ([n for n, _ in table_models], len(pop_models), [n[:16] for n, _ in pop_models[:4]]))


def decide(models, S, obj, priv, seed_f=7919):
    if not models: return None
    S_est = kglite.encode_state(obs_my, my, C, obs_op.get('private') if priv else None)
    rng = random.Random(seed_f); futures = [list(known) + [rng.choice(SHOPS) for _ in range(8 - len(known))] for _ in range(S)]
    off = T0 * REC; n = 719 - T0; best = None
    for name in truth:
        A = enc[name]; tot = 0.0; w = 0; k = 0
        for _, B in models:
            for sh in futures:
                kglite.set_shop_schedule(sh); L = kglite.Lite(1); L.set_flat(S_est, 0)
                a, b = (A, B) if my == 0 else (B, A)
                m0, m1, _ = L.rollout(a[off:], b[off:], n); mg = (m0 - m1) if my == 0 else (m1 - m0); tot += mg; k += 1; w += 1 if mg > 0 else 0
        v = (w / k + 1e-7 * tot / k) if obj == 'win' else tot / k
        if best is None or v > best[0]: best = (v, name)
    kglite.set_shop_schedule([]); return best[1]


for label, models, S, obj, priv in (('线上≈ table K3 S3 margin', table_models, 3, 'margin', 0), ('pop K8 S3 margin', pop_models, 3, 'margin', 0), ('pop K8 S8 margin', pop_models, 8, 'margin', 0), ('pop K8 S8 win', pop_models, 8, 'win', 0), ('pop K8 S16 win', pop_models, 16, 'win', 0), ('pop K8 S8 win +真私有', pop_models, 8, 'win', 1), ('table K3 S16 win', table_models, 16, 'win', 0)):
    pick = decide(models, S, obj, priv)
    if pick is None: print('  %-28s 无模型' % label); continue
    print('  %-28s 选 %-24s 真实差额 %+7.0f 名次 %3d/%d' % (label, pick[:24], truth[pick], rank[pick], len(truth)))
