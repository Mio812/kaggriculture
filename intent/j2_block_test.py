# -*- coding: utf-8 -*-
# J2 块编译器验证(0914):在 PET_CAFE×5 局(108822693, 我方席 0, 萝卜 $348 无人供)用真实状态 + 真对手录带 + 真店序, 比较
#   路线原样 vs 路线 + 萝卜块(起始日 / 施肥 变体)的终局钱差, 并核 telemetry 产量。用法: T0=288 python intent/j2_block_test.py [replay] [T0]
import os, sys, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite, blocks
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
lib, C = kglite.load(); assert lib
fn = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/ladder_56221560/108822693.json'
T0 = int(sys.argv[2]) if len(sys.argv) > 2 else int(os.environ.get('T0', '288'))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
def full_route(rid):
    T = ROUTES[rid]
    return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
obs = st[T0][my]['observation']; S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private'))
shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops'])
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
rid = TABLE.get(tuple(shops_now[:2]), 0); T = full_route(rid)
print('局 %s 席 %d T0=%d 店序 %s 表路线 r%d 钱 %.0f' % (os.path.basename(fn), my, T0, true_shops, rid, obs['farms'][my]['money']))


def truth(tape_rec):
    kglite.set_shop_schedule(true_shops); L = kglite.Lite(1); L.set_flat(S_true, 0)
    a, b = (tape_rec, opp_tape) if my == 0 else (opp_tape, tape_rec)
    m0, m1, n = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0); tel = L.telemetry(my); kglite.set_shop_schedule([])
    return ((m0 - m1) if my == 0 else (m1 - m0), (m0 if my == 0 else m1), tel['produced'].get('CARROT', 0), tel['sold'].get('CARROT', 0), tel['refused_land'], tel['refused_seed'], tel['refused_hire'])


base = kglite.encode_tape(T, 719, C)
print('路线原样: 钱差 %+.0f 我钱 %.0f 萝卜产 %d 卖 %d 拒(地/种/雇) %d/%d/%d' % truth(base))
for crop, start, fert in (('CARROT', T0 // 24, False), ('CARROT', T0 // 24, True), ('CARROT', T0 // 24 + 3, False), ('CARROT', T0 // 24 + 3, True), ('TOMATO', 18, True)):
    t0 = time.time()
    acts, comp = blocks.compile_block(kglite, C, S_true, T0, T, opp_tape, my=my, crop=crop, start_day=start, fert=fert, shops=true_shops)
    rec = kglite.encode_tape(acts, 719, C); tc = time.time() - t0
    r = truth(rec)
    print('路线 + %s块 起 d%d 施肥=%s: 钱差 %+.0f 我钱 %.0f 萝卜产 %d 卖 %d 拒(地/种/雇) %d/%d/%d | 编译期终局 %s | 编译 %.2fs' % ((crop, start, fert) + r + (comp, tc)))

# ---- 边际账:块 vs 原样 的 收入/支出/萝卜价路径(每 2 天 h0)
def path(tape_rec, label):
    kglite.set_shop_schedule(true_shops); L = kglite.Lite(1); L.set_flat(S_true, 0)
    a, b = (tape_rec, opp_tape) if my == 0 else (opp_tape, tape_rec); REC = C["REC"]; prices = []
    for t in range(T0, 719):
        if t % 48 == 0:
            S = L.observe_flat(); prices.append("d%d:$%d/%d" % (t // 24, int(S[21 + 1]), int(S[12 + 1]) - 10000))
        L.step_rec(a[t * REC:(t + 1) * REC], b[t * REC:(t + 1) * REC])
    tel = L.telemetry(my); telo = L.telemetry(1 - my); kglite.set_shop_schedule([])
    print("%-22s 我 收入 %.0f 支出 %.0f 雇工费 %.0f | 对手 收入 %.0f 卖萝卜 %d | 萝卜价/库存差 %s" % (label, tel["sell_revenue"], tel["total_spend"], tel["hire_paid"], telo["sell_revenue"], telo["sold"].get("CARROT", 0), " ".join(prices)))
path(base, "原样")
for crop, start, fert in (("CARROT", 12, False), ("CARROT", 12, True)):
    acts, comp = blocks.compile_block(kglite, C, S_true, T0, T, opp_tape, my=my, crop=crop, start_day=start, fert=fert, shops=true_shops)
    path(kglite.encode_tape(acts, 719, C), "%s d%d fert=%s" % (crop, start, fert))
