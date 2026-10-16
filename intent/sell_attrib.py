# -*- coding: utf-8 -*-
# 卖法归因(0915):同一路线, 路线录带 vs 本体动作, kglite 固定店序重放, 每步记录卖单前的市场价, 收入 ≈ Σ 件数 × 步前价(大批同步卖会高估, 真值用遥测校准)。
#   输出: 每品类 卖出件数 / 近似收入 / 均价 / 批次大小分位;每日夜里丢弃;h1 一次卖出的占比。用法: RID=0 ACTS=index/compiled_route0.json python intent/sell_attrib.py
import os, sys, json, array, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so'); lib, C = kglite.load(); assert lib
RID = int(os.environ.get('RID', '0')); plan = json.load(open('/mnt/d/kaggle/data/index/plan_route%d.json' % RID)); SHOPS = plan['shops']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
TAPE = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:ES] + ROUTES[ER][ES:]
OURS = json.load(open(os.environ.get('ACTS', '/mnt/d/kaggle/data/index/compiled_route%d.json' % RID)))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; REC = C['REC']; ITEMS = kglite.ITEM_NAMES[:9]


def run(acts):
    kglite.set_shop_schedule(SHOPS); L = kglite.Lite(1000003); R = kglite.encode_tape(acts, 719, C); Z = kglite.encode_tape([PASS], 1, C)
    qty = collections.Counter(); rev = collections.Counter(); batches = collections.defaultdict(list); byhour = collections.Counter(); disc = {}
    prev_disc = collections.Counter(); prev_sold = collections.Counter(); prev_rev = 0.0
    for t in range(719):
        S = L.observe_flat(); price = {nm: S[21 + i] for i, nm in enumerate(ITEMS)}
        L.step_rec(array.array('i', R[t * REC:(t + 1) * REC]), Z)
        tel = L.telemetry(0); sold = {k: int(v) for k, v in tel['sold'].items()}; dr = tel['sell_revenue'] - prev_rev; prev_rev = tel['sell_revenue']
        dq = {k: v - prev_sold[k] for k, v in sold.items() if v - prev_sold[k] > 0}; prev_sold = collections.Counter(sold)
        if dq:
            w = {k: v * price.get(k, 0) for k, v in dq.items()}; tw = sum(w.values()) or 1.0
            for k, v in dq.items(): qty[k] += v; rev[k] += dr * w[k] / tw; batches[k].append(v)
            byhour[t % 24] += dr
        if (t + 1) % 24 == 0:
            d = {k: int(v) - prev_disc[k] for k, v in tel['discarded'].items() if int(v) - prev_disc[k] > 0}
            if d: disc[t // 24] = d
            prev_disc = collections.Counter({k: int(v) for k, v in tel['discarded'].items()})
    tel = L.telemetry(0); kglite.set_shop_schedule([])
    return qty, rev, batches, byhour, disc, L.money(0), tel


def show(name, r):
    qty, rev, batches, byhour, disc, money, tel = r
    print('%s 终局 %.0f 收入 %.0f' % (name, money, tel['sell_revenue']))
    for it in ITEMS:
        if not qty[it]: continue
        b = sorted(batches[it]); q = lambda p: b[min(len(b) - 1, int(p * len(b)))]
        print('   %-11s 卖 %4d 件 收入 %7.0f 均价 %6.1f | 批次 %3d 次 中位 %2d 90分位 %2d 最大 %2d' % (it, qty[it], rev[it], rev[it] / qty[it], len(b), q(.5), q(.9), b[-1]))
    tot = sum(byhour.values())
    print('   按小时收入占比: ' + ' '.join('h%d %.0f%%' % (h, 100.0 * byhour[h] / max(1, tot)) for h in sorted(byhour) if byhour[h] / max(1, tot) >= 0.02))
    print('   夜里丢弃(日: 品类数): %s' % ({d: v for d, v in disc.items()} if disc else '无'))


show('路线 %d' % RID, run(TAPE))
show('本体     ', run(OURS))
