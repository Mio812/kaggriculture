# -*- coding: utf-8 -*-
# 本体事后审计(0915, E3 第一步):对一局天梯回放, 在 T0 步取【真实状态】(双方私有全知), 让本体 v3 从此按「当前路线的计划(+编辑)」闭环执行到终局,
#   对手 = 真实录带 + 原局种子 + 原局店序 ⇒ 真实差额;与实际结果 / 事后最优语料续带 对照。回答:自造续带能不能赢过库里的带、能不能救「库里没赢家」的局。
#   用法: T0=216 python intent/body_hindsight.py <replay.json> [my_seat]   变体由 VARIANTS 环境变量给(默认 base,cow2,sheep2,goose3,cow3sheep2)
import os, sys, json, array, hashlib, zlib, base64, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite, compiler, compiler4
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
PASS = compiler.PASS; T0 = int(os.environ.get('T0', '216')); REC = C['REC']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2)); SK = V.get('state_keys') or {}
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); TAPES = LIB['tapes']; BY_KEY = LIB['by_key']; LIB_FROM = int(LIB['from'])
VARIANTS = os.environ.get('VARIANTS', 'base,cow2,sheep2,goose3,cow3sheep2').split(',')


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
fin = g.observe(0); actual = fin['farms'][my]['money'] - fin['farms'][op]['money']
shops = list(fin['town']['unlocked_shops']); OPP_REC = kglite.encode_tape(OPA, 719, C)
mykey = state_key(obs_my, my)
# 当前路线 = 144..T0 步动作与我方一致最多的路线
def same(a, b): return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
best_rid, best_n = 0, -1
for rid in sorted(ROUTES):
    T = full_route(rid); n = sum(1 for t in range(144, T0) if t < len(T) and same(T[t], MYA[t]))
    if n > best_n: best_rid, best_n = rid, n
plan = json.load(open('/mnt/d/kaggle/data/index/plan_route%d.json' % best_rid))
print('%s: %s(席%d) vs %s | 实际差额 %+.0f | T0=%d 路线 %d(前缀一致 %d/%d 步) 键 %s' % (os.path.basename(rp), names[my], my, names[op], actual, T0, best_rid, best_n, T0 - 144, mykey[:10]))


def play_true(my_tape):
    kglite.set_shop_schedule(shops); L = kglite.Lite(seed); R = kglite.encode_tape(my_tape, 719, C)
    for t in range(719):
        a = array.array('i', R[t * REC:(t + 1) * REC]); b = array.array('i', OPP_REC[t * REC:(t + 1) * REC])
        L.step_rec(a, b) if my == 0 else L.step_rec(b, a)
    m = (L.money(0), L.money(1)); kglite.set_shop_schedule([]); return m[my] - m[op]


# 库里的候选(事后真值)
cands = []
for rid in sorted(ROUTES):
    if (SK.get(str(rid)) or {}).get(str(T0)) == mykey: cands.append(('route%d' % rid, full_route(rid)[T0:]))
for tid in (BY_KEY.get(str(T0)) or {}).get(mykey, []): cands.append(('corpus:' + tid[:12], tape_suffix(tid, T0)))
truth = {}
for name, suf in cands:
    tape = MYA[:T0] + list(suf)[:719 - T0]
    while len(tape) < 719: tape.append(PASS)
    truth[name] = play_true(tape)
if truth:
    order = sorted(truth, key=lambda k: -truth[k])
    print('  库候选 %d | 最优 %s %+.0f | 能赢 %d | 中位 %+.0f' % (len(truth), order[0], truth[order[0]], sum(1 for v in truth.values() if v > 0), sorted(truth.values())[len(truth) // 2]))
else: print('  库候选 0')

# 本体闭环(双方私有全知的真实状态)
S = kglite.encode_state(obs_my, my, C, obs_op.get('private'))
if my == 1:                                                                    # 本体只会以 p0 身份执行 ⇒ 把两方农场对调后再跑(引擎对称)
    FB, FL = C['FBASE'], C['FLEN']; S2 = array.array('d', S); S2[FB:FB + FL] = S[FB + FL:FB + 2 * FL]; S2[FB + FL:FB + 2 * FL] = S[FB:FB + FL]; S = S2
st = compiler.State(S, C, 0); day = T0 // 24


def edited(plan, spec):
    p = json.loads(json.dumps(plan)); adds = []
    import re
    for an, key in (('COW', 'cow'), ('SHEEP', 'sheep'), ('GOOSE', 'goose')):
        m = re.search(key + r'(\d+)', spec)
        if m: adds.append((an, int(m.group(1))))
    if not adds: return p
    used = set(tuple(xy) for _, _, xy, _ in p['place']) | set(tuple(map(int, k.split(','))) for k, ev in p['plant'].items() if any(int(d) > day for d, _ in ev))   # 只避开未来还有计划事件的格
    free = [(x, y) for y in range(10) for x in range(10) if st.tile(x, y)['kind'] in (0, 2) and (x, y) not in used]
    if os.environ.get('SHOW_TEL'): print('    编辑 %s: 空格 %d' % (spec, len(free)))
    free.sort(key=lambda xy: min(abs(xy[0] - c[0]) + abs(xy[1] - c[1]) for c in compiler.CORE))
    for an, n in adds:
        for _ in range(n):
            if not free: break
            xy = free.pop(0); p['place'].append([day, 1, list(xy), an]); p['build'].append([day, 1, list(xy), 'BUILD_COOP' if an == 'GOOSE' else 'BUILD_PASTURE'])
            p['buys'].setdefault(str(day), []).append([1, 'BUY_ANIMAL', an, 1])
    return p


res = {}
for spec in VARIANTS:
    p2 = edited(plan, spec); comp = compiler4.Compiler4(p2, kglite, C, min_rate=float(os.environ.get('MIN_RATE', '6')), cash_drop=float(os.environ.get('CASH_DROP', '300')), water_all=bool(int(os.environ.get('WATER_ALL', '0'))), drop_items=int(os.environ.get('DROP_ITEMS', '8')), pk_weight=float(os.environ.get('PK_WEIGHT', '3')), slack=int(os.environ.get('SLACK', '0'))); comp.planday_w = float(os.environ.get('PLANDAY_W', '0.5')); comp.market_plan = bool(int(os.environ.get('MARKET_PLAN', '0'))); comp.overflow_drop = int(os.environ.get('OVERFLOW_DROP', '0')); comp.step_guard = bool(int(os.environ.get('STEP_GUARD', '1'))); comp.walk_cap = float(os.environ.get('WALK_CAP', '0')); comp.final_chunk = bool(int(os.environ.get('FINAL_CHUNK', '0'))); comp.live_price = bool(int(os.environ.get('LIVE_PRICE', '1'))); comp.water_events = bool(int(os.environ.get('WATER_EVENTS', '1'))); comp.fert_grain = bool(int(os.environ.get('FERT_GRAIN', '0'))); comp.feed_price = bool(int(os.environ.get('FEED_PRICE', '1'))); comp.endgame_drop = bool(int(os.environ.get('ENDGAME_DROP', '1'))); comp.sell_hourly = bool(int(os.environ.get('SELL_HOURLY', '0'))); comp.fill_last = int(os.environ.get('FILL_LAST', '26'))
    # 对手录带按席位放到 p1 侧:本体 run 里 p0 = 我方, opp_tape_rec = 对手
    if os.environ.get('TAPE_MARKET'): comp.market_override = {t: MYA[t].get('market') or [] for t in range(T0, 719)}
    acts, m0, m1, tel = comp.run(seed, opp_tape_rec=OPP_REC, shops=shops, start_step=T0, start_state=S, prefix_acts=MYA[:T0])
    res[spec] = m0 - m1
    if os.environ.get('SHOW_TEL'): print('    %s 我 %.0f 对 %.0f 产 %s 卖 %s 收 %.0f 支 %.0f 丢 %s' % (spec, m0, m1, {k[:4]: int(v) for k, v in tel['produced'].items() if v}, {k[:4]: int(v) for k, v in tel['sold'].items() if v}, tel['sell_revenue'], tel['total_spend'], {k[:4]: int(v) for k, v in tel['discarded'].items() if v}))
print('  本体变体: ' + ' | '.join('%s %+.0f' % (k, v) for k, v in res.items()) + ' || 实际 %+.0f 库最优 %+.0f' % (actual, max(truth.values()) if truth else float('nan')))
