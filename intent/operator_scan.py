# -*- coding: utf-8 -*-
# 适应层离线仪器(0914):在路线上试「不改走位」的安全算子, 用真对手 + 真店序 rollout 看真值增益:
#   OP feed_off:<ANIMAL>:<day>  = 从第 day 天起不再喂/照料该种畜(FEED/CARE→PASS), 并把之后每日路线的 BUY_PRODUCT WHEAT 减去当日省下的喂食数;
#   OP hold:<ITEM>:<day>        = 从第 day 天起不卖该品(SELL 去掉), d29 h1 一次卖光。
#   单位站在哪块畜栏由路线单机重放得到(位置只由我方动作决定)。用法: T0=288 python intent/operator_scan.py
import os, sys, json, glob, collections, copy
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
T0 = int(os.environ.get('T0', '288'))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]


def unit_tiles(T):
    """单机重放路线: (step, unit) -> 该单位动作时所站格上的畜种(无则 None)"""
    g = kagsim.Game(1000003); out = {}
    for t in range(719):
        o = g.observe(0); f = o['farms'][0]; pos = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
        a = T[t] if t < len(T) else PASS
        for u, act in enumerate([a.get('farmer') or ['PASS']] + list(a.get('hands') or [])):
            if u < len(pos) and act and act[0] in ('FEED', 'CARE'):
                x, y = pos[u]; tile = f['tiles'][y][x]
                out[(t, u)] = tile.get('animal') if isinstance(tile, dict) else None
        g.step(a, PASS)
    return out


def apply_op(T, op, ut):
    kind, arg, day = op.split(':'); day = int(day); T2 = [dict(a) for a in T]
    if kind in ('feed_off', 'feed_alt'):
        saved = collections.Counter()
        for t in range(day * 24, 719):
            if kind == 'feed_alt' and ((t // 24) - day) % 2 == 0: continue          # 隔天喂:偶数日照喂(避免连续 2 夜未喂出逃)
            a = T2[t]; units = [list(a.get('farmer') or ['PASS'])] + [list(h) for h in (a.get('hands') or [])]
            for u, act in enumerate(units):
                if act and act[0] in ('FEED', 'CARE') and ut.get((t, u)) == arg:
                    units[u] = ['PASS']
                    if act[0] == 'FEED': saved[t // 24] += 1
            a['farmer'] = units[0]; a['hands'] = units[1:]
        # 之后每日买麦减去当日省下的喂食数(从当日第一张 BUY_PRODUCT WHEAT 减起)
        for d, n in saved.items():
            for t in range(d * 24, min(719, d * 24 + 24)):
                mk = [list(m) for m in (T2[t].get('market') or [])]; changed = False
                for m in mk:
                    if n > 0 and m and m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT':
                        k = min(n, int(m[2])); m[2] = int(m[2]) - k; n -= k; changed = True
                if changed: T2[t]['market'] = [m for m in mk if not (m[0] == 'BUY_PRODUCT' and int(m[2]) <= 0)]
    elif kind == 'hold':
        for t in range(day * 24, 719):
            mk = [list(m) for m in (T2[t].get('market') or [])]
            T2[t]['market'] = [m for m in mk if not (m and m[0] == 'SELL' and m[1] == arg)]
        T2[697]['market'] = [['SELL', arg, 200]] + list(T2[697].get('market') or [])
    return T2


files = sorted(glob.glob('/mnt/d/kaggle/data/ladder_562*/1*.json')) + ['/mnt/d/download/108793594.json']
OPS = ['feed_alt:SHEEP:%d' % (T0 // 24), 'feed_alt:COW:%d' % (T0 // 24), 'feed_alt:GOOSE:%d' % (T0 // 24), 'feed_off:GOOSE:%d' % (T0 // 24)]
agg = collections.Counter(); pos_cnt = collections.Counter(); n = 0; best_sum = 0.0; best_wins = 0; base_wins = 0
cache_ut = {}
for fn in files:
    j = json.load(open(fn)); st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]['observation']; S_true = kglite.encode_state(obs, my, C, st[T0][op]['observation'].get('private'))
    shops_now = list(obs['town']['unlocked_shops']); true_shops = list(st[-1][my]['observation']['town']['unlocked_shops'])
    opp_tape = kglite.encode_tape([((st[t + 1][op].get('action')) or PASS) for t in range(719)], 719, C)
    rid = TABLE.get(tuple(shops_now[:2]), 0); T = full_route(rid)
    if rid not in cache_ut: cache_ut[rid] = unit_tiles(T)
    ut = cache_ut[rid]
    def truth(T2):
        kglite.set_shop_schedule(true_shops); L = kglite.Lite(1); L.set_flat(S_true, 0); rec = kglite.encode_tape(T2, 719, C)
        a, b = (rec, opp_tape) if my == 0 else (opp_tape, rec); m0, m1, _ = L.rollout(a[T0 * C['REC']:], b[T0 * C['REC']:], 719 - T0); kglite.set_shop_schedule([])
        return (m0 - m1) if my == 0 else (m1 - m0)
    base = truth(T); vals = {o: truth(apply_op(T, o, ut)) for o in OPS}
    prices = obs['market']['prices']
    best = max(vals, key=vals.get); best_sum += max(base, vals[best]); best_wins += max(base, vals[best]) > 0; base_wins += base > 0
    for o, v in vals.items(): agg[o] += v - base; pos_cnt[o] += (v - base) > 0
    n += 1
    print('%s 席%d r%-2d 价 毛%3d 奶%3d 莓%3d | 原样 %+7.0f | %s' % (os.path.basename(fn)[:9], my, rid, prices['WOOL'], prices['MILK'], prices['STRAWBERRY'], base, ' '.join('%s %+6.0f' % (o.split(':')[0][:4] + o.split(':')[1][:3], vals[o] - base) for o in OPS)), flush=True)
print('%d 局 T0=%d: 原样均差胜 %d | 逐局取最佳算子(含原样) %+.0f 胜 %d | 各算子均 Δ / 正局数: %s' % (n, T0, base_wins, best_sum / n, best_wins, ' '.join('%s:%+.0f/%d' % (o, agg[o] / n, pos_cnt[o]) for o in OPS)))
