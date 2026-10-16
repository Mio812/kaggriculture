# -*- coding: utf-8 -*-
# 判断层事后审计(0915):对一局天梯回放, 在每个决策步(144/216/288/360)用【我方真实前缀 + 候选续带】对【对手真实录带 + 原局种子 + 原局店序】重放到终局,
#   给出:实际差额、事后最优候选及其差额、实际选择在候选里的名次、候选数。候选 = 64 条路线(144 步: 全部;之后: 状态键相同的)∪ 语料库同状态键的续带(216/288/360)。
#   用法: python intent/hindsight_audit.py <replay.json> [my_seat]
import os, sys, json, array, hashlib, zlib, base64, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2)); SK = V.get('state_keys') or {}
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); TAPES = LIB['tapes']; BY_KEY = LIB['by_key']; LIB_FROM = int(LIB['from'])
DECISIONS = [144, 216, 288, 360]
KEY2 = os.environ.get('KEY2', '0') == '1'                                   # 放宽键(kind+what 每格 + 农夫位置), 见 key2_build.py
K2 = json.load(open('/mnt/d/kaggle/data/index/key2_0915.json')) if KEY2 else None


def _cell2(x):
    if x is None or not isinstance(x, dict) or x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '')


def state_key2(obs):
    f = obs['farms'][int(obs.get('player', 0))]; h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
    return h([[_cell2(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])


def _cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'), x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))


def state_key(obs):
    f = obs['farms'][int(obs.get('player', 0))]; h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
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
# 原局店序 + 各决策步我方状态键(kagsim 重放)
g = kagsim.Game(seed); keys = {}; keys2 = {}
for t in range(719):
    if t in DECISIONS: o = g.observe(my); keys[t] = state_key(o); keys2[t] = state_key2(o)
    g.step(*( (MYA[t], OPA[t]) if my == 0 else (OPA[t], MYA[t]) ))
fin = g.observe(0)['farms']; shops = list(g.observe(0)['town']['unlocked_shops'])
print('%s: %s(席%d) vs %s | seed %d | 复现 我 %.0f 对 %.0f (回放 %s) | 店序 %s' % (os.path.basename(rp), names[my], my, names[op], seed, fin[my]['money'], fin[op]['money'], [ST[-1][s].get('reward') for s in (0, 1)], [s[:5] for s in shops]))
OPP_REC = kglite.encode_tape(OPA, 719, C)


def play(my_tape):
    kglite.set_shop_schedule(shops); L = kglite.Lite(seed); R = kglite.encode_tape(my_tape, 719, C); RECN = C['REC']
    for t in range(719):
        a = array.array('i', R[t * RECN:(t + 1) * RECN]); b = array.array('i', OPP_REC[t * RECN:(t + 1) * RECN])
        L.step_rec(a, b) if my == 0 else L.step_rec(b, a)
    m = (L.money(0), L.money(1)); kglite.set_shop_schedule([]); return m[my] - m[op], m[my]


base_margin, base_money = play(MYA)
print('  实际(kglite 复现): 我 %.0f 差额 %+.0f' % (base_money, base_margin))
for T0 in DECISIONS:
    cands = []
    if T0 == 144:
        cands = [('route%d' % rid, full_route(rid)[T0:]) for rid in sorted(ROUTES)]
        if os.environ.get('POP', '0') == '1':                              # 人群当候选库: d6 同状态键(key2@144)且前两家店相同的整带, 按 score 取前 POP_N
            PK = json.load(open('/mnt/d/kaggle/data/index/pop_key144_0915.json')); mk = keys2.get(144)
            pool = [(tid, v) for tid, v in PK.items() if v['k144'] == mk and v['shops'][:2] == shops[:2] and tid.split('_s')[0] != os.path.basename(rp).split('.')[0]]
            pool.sort(key=lambda kv: -kv[1]['score'])
            for tid, v in pool[:int(os.environ.get('POP_N', '100'))]:
                p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
                if os.path.exists(p): cands.append(('pop:' + tid, json.load(open(p))['tape'][T0:]))
            print('    人群候选(同 d6 键 + 同前缀): 池 %d 取 %d' % (len(pool), min(len(pool), int(os.environ.get('POP_N', '100')))))
    elif KEY2:
        k = keys2[T0]
        for rid in sorted(ROUTES):
            if (K2['routes'].get(str(rid)) or {}).get(str(T0)) == k: cands.append(('route%d' % rid, full_route(rid)[T0:]))
        for tid, kk in K2['corpus'].items():
            if kk.get(str(T0)) == k and tid in TAPES: cands.append(('corpus:' + tid, tape_suffix(tid, T0)))
    else:
        k = keys[T0]
        for rid in sorted(ROUTES):
            rk = (SK.get(str(rid)) or {}); rk = rk.get(str(T0)) or rk.get(T0)
            if rk == k: cands.append(('route%d' % rid, full_route(rid)[T0:]))
        for tid in (BY_KEY.get(str(T0)) or {}).get(k, []): cands.append(('corpus:' + tid, tape_suffix(tid, T0)))
    if not cands: print('  T0=%d 无候选(键 %s)' % (T0, keys.get(T0))); continue
    res = []
    for name, suf in cands:
        tape = MYA[:T0] + list(suf)[:719 - T0]
        while len(tape) < 719: tape.append(PASS)
        margin, money = play(tape); same = all(json.dumps(tape[t], sort_keys=True) == json.dumps(MYA[t], sort_keys=True) for t in range(T0, min(719, T0 + 72)))
        res.append((margin, money, name, same))
    res.sort(reverse=True); rank_actual = next((i + 1 for i, r in enumerate(res) if r[3]), None); n_win = sum(1 for r in res if r[0] > 0)
    if str(T0) in os.environ.get('SHOW', ''): print('    候选差额(前 12):', [(r[2].replace('corpus:', 'c:')[:14], int(r[0])) for r in res[:12]])
    top = res[0]; chosen = [r for r in res if r[3]]
    print('  T0=%3d 候选 %3d | 事后最优 %-22s 差额 %+7.0f 钱 %6.0f | 实际选择名次 %s(差额 %+.0f) | 能赢的候选 %d/%d' % (T0, len(res), top[2][:22], top[0], top[1], rank_actual, chosen[0][0] if chosen else base_margin, n_win, len(res)))
