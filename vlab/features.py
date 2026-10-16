"""phi(obs) —— 只用 player-0 视角(规划器在线可得的全部信息), 输出定长 float32 向量。

设计依据 V_DESIGN §3。所有特征都能从**单帧** observe(0) 算出(推断 API 是 predict(obs)),
所以「对手供给」只能用单帧代理: 市场库存相对初值 10000 的偏移(= 双方净供给 − 商店排水的累计),
以及它的日均。真正的多帧反推(infer_opp_stream)留给 v2。

对手头(y_opp)用**同一套 p0 视角特征**训练, 不做角色对称:
线上我们永远看不到对手的仓/种子/背包, 对称特征化需要那三样 ⇒ 会造成训练/推断信息集不一致
(PTCG「特权信息进 critic 实测变差」同族坑)。因此 opp 头就在可见信息上学, 预期 MAE 更大, 如实报。
"""
import numpy as np

ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
STOCK = ITEMS + ('GOOSE', 'COW', 'SHEEP')
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
ANIMALS = ('GOOSE', 'COW', 'SHEEP')
SHOPS = ('BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE')
MASK = {'BAKERY': ('EGG', 'WHEAT'), 'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'),
        'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'), 'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'),
        'PET_CAFE': ('CARROT',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'),
        'YARN_STORE': ('WOOL',)}
MULT = {'PET_CAFE': 2, 'YARN_STORE': 2}
BASE_PX = {'WHEAT': 25.0, 'CARROT': 35.0, 'TOMATO': 60.0, 'STRAWBERRY': 120.0, 'MELON': 250.0,
           'EGG': 50.0, 'MILK': 160.0, 'WOOL': 200.0, 'FERTILIZER': 100.0}
INV0 = 10000.0
AGE_BUCKETS = ((0, 2), (3, 6), (7, 11), (12, 99))
_INTERVAL = {'GOOSE': (1, 'EGG'), 'COW': (2, 'MILK'), 'SHEEP': (3, 'WOOL')}


# ---------------------------------------------------------------- 名字表(与向量顺序严格对应)
def feature_names():
    n = []
    n += ['day', 'hour', 'step', 'days_left', 'steps_left', 'day_frac']
    n += ['money_me', 'money_opp', 'money_diff']
    n += ['shed_%s' % k for k in STOCK]
    n += ['seed_%s' % c for c in CROPS]
    n += ['carr_%s' % k for k in STOCK]
    n += ['n_units', 'carried_total']
    for c in CROPS:
        for i, _ in enumerate(AGE_BUCKETS):
            n.append('crop_%s_age%d' % (c, i))
    n += ['crop_%s_n' % c for c in CROPS]
    n += ['crop_%s_yu' % c for c in CROPS]
    n += ['crop_%s_watered' % c for c in CROPS]
    n += ['crop_%s_unwat' % c for c in CROPS]
    n += ['crop_%s_fert' % c for c in CROPS]
    n += ['an_%s_n' % a for a in ANIMALS]
    n += ['an_%s_fed' % a for a in ANIMALS]
    n += ['an_%s_cared' % a for a in ANIMALS]
    n += ['an_%s_fertav' % a for a in ANIMALS]
    n += ['an_%s_yu' % a for a in ANIMALS]
    n += ['an_%s_care_bonus' % a for a in ANIMALS]
    n += ['an_%s_unfed' % a for a in ANIMALS]
    n += ['struct_empty', 'n_hands', 'hires_today', 'n_quads', 'free_tiles', 'locked_tiles', 'plant_tiles', 'animal_tiles']
    n += ['px_%s' % it for it in ITEMS]
    n += ['inv_%s' % it for it in ITEMS]
    n += ['pxrel_%s' % it for it in ITEMS]
    n += ['shop_%s' % s for s in SHOPS]
    n += ['n_shops', 'shop_drain_%s' % 'tot']
    n += ['demand_%s' % it for it in ITEMS]
    n += ['osup_%s' % it for it in ITEMS]
    n += ['osup_rate_%s' % it for it in ITEMS]
    n += ['opp_an_%s_n' % a for a in ANIMALS]
    n += ['opp_an_%s_yu' % a for a in ANIMALS]
    n += ['opp_crop_%s_n' % c for c in CROPS]
    n += ['opp_crop_%s_yu' % c for c in CROPS]
    n += ['opp_n_hands', 'opp_n_quads', 'opp_free_tiles', 'opp_plant_tiles', 'opp_animal_tiles', 'opp_struct_empty']
    n += ['tv1_total', 'tv1_shed', 'tv1_animals', 'tv1_crops']
    n += ['otv_visible', 'otv_animals', 'otv_crops']
    n += ['shed_value', 'carried_value', 'stock_units_total']
    return n


NAMES = feature_names()
NF = len(NAMES)
IDX = {k: i for i, k in enumerate(NAMES)}


# ---------------------------------------------------------------- 手写终值代理 tv1(原型 _terminal_value 的逐行复刻)
def tv1(ob, seat=0, use_priv=None):
    """planner_proto2._terminal_value 的复刻(带席位参数)。priv 只属于观测方。"""
    pr = (ob.get('market') or {}).get('prices') or {}
    day = ob['day']
    if use_priv is None:
        use_priv = (seat == 0)
    priv = (ob.get('private') or {}) if use_priv else {}
    v = 0.0
    for it, q in (priv.get('shed') or {}).items():
        if it in pr:
            v += q * float(pr[it])
    for inv in (priv.get('inventories') or []):
        for it, q in inv.items():
            if it in pr:
                v += q * float(pr[it])
    for row in ob['farms'][seat]['tiles']:
        for t in row:
            if not isinstance(t, dict):
                continue
            if t.get('animal') in _INTERVAL:
                iv, prod = _INTERVAL[t['animal']]
                rem = max(0, (29 - day) // iv)
                v += rem * 2.0 * float(pr.get(prod, 0)) * 0.6 + t.get('yield_units', 0) * float(pr.get(prod, 0))
            elif t.get('kind') == 'PLANT':
                crop = t.get('crop'); age = day - t.get('planted_day', day); yu = t.get('yield_units', 0)
                if crop == 'STRAWBERRY':
                    rem = sum(1 for a in (9, 11, 13, 15) if a > age)
                    v += (yu + rem * 3.0) * float(pr.get(crop, 0)) * 0.6
                elif crop in pr:
                    v += max(yu, 3.0) * float(pr.get(crop, 0)) * 0.6
    return v


def _tv_parts(ob, seat, use_priv=None):
    """tv1 拆成 shed / animals / crops 三段(shed 段只有观测方自己有)。"""
    pr = (ob.get('market') or {}).get('prices') or {}
    day = ob['day']
    if use_priv is None:
        use_priv = (seat == 0)
    priv = (ob.get('private') or {}) if use_priv else {}
    vs = 0.0
    for it, q in (priv.get('shed') or {}).items():
        if it in pr:
            vs += q * float(pr[it])
    for inv in (priv.get('inventories') or []):
        for it, q in inv.items():
            if it in pr:
                vs += q * float(pr[it])
    va = vc = 0.0
    for row in ob['farms'][seat]['tiles']:
        for t in row:
            if not isinstance(t, dict):
                continue
            if t.get('animal') in _INTERVAL:
                iv, prod = _INTERVAL[t['animal']]
                rem = max(0, (29 - day) // iv)
                va += rem * 2.0 * float(pr.get(prod, 0)) * 0.6 + t.get('yield_units', 0) * float(pr.get(prod, 0))
            elif t.get('kind') == 'PLANT':
                crop = t.get('crop'); age = day - t.get('planted_day', day); yu = t.get('yield_units', 0)
                if crop == 'STRAWBERRY':
                    rem = sum(1 for a in (9, 11, 13, 15) if a > age)
                    vc += (yu + rem * 3.0) * float(pr.get(crop, 0)) * 0.6
                elif crop in pr:
                    vc += max(yu, 3.0) * float(pr.get(crop, 0)) * 0.6
    return vs, va, vc


# ---------------------------------------------------------------- phi
def phi(ob, out=None, seat=0):
    """seat=0: obs 来自 observe(0), farms[0] 是我方。seat=1 时整体镜像(天梯可能坐 1 号位)。
    ob['private'] 永远是**观测方自己**的私有信息, 与 seat 无关。"""
    v = np.zeros(NF, dtype=np.float32) if out is None else out
    day = float(ob['day']); hour = float(ob['hour']); step = float(ob.get('step', day * 24 + hour))
    i = 0
    v[i] = day; v[i + 1] = hour; v[i + 2] = step
    v[i + 3] = 29.0 - day; v[i + 4] = 719.0 - step; v[i + 5] = day / 29.0
    i += 6

    f0 = ob['farms'][seat]; f1 = ob['farms'][1 - seat]
    m0 = float(f0.get('money', 0.0)); m1 = float(f1.get('money', 0.0))
    v[i] = m0; v[i + 1] = m1; v[i + 2] = m0 - m1
    i += 3

    priv = ob.get('private') or {}
    shed = priv.get('shed') or {}
    for k in STOCK:
        v[i] = float(shed.get(k, 0)); i += 1
    seeds = priv.get('seeds') or {}
    for c in CROPS:
        v[i] = float(seeds.get(c, 0)); i += 1
    invs = priv.get('inventories') or []
    carr = {k: 0.0 for k in STOCK}
    for inv in invs:
        for k, q in (inv or {}).items():
            if k in carr:
                carr[k] += float(q)
    for k in STOCK:
        v[i] = carr[k]; i += 1
    v[i] = float(len(invs)); v[i + 1] = float(sum(carr.values())); i += 2

    # --- 我方瓷砖
    pr = (ob.get('market') or {}).get('prices') or {}
    cb = {c: [0.0] * len(AGE_BUCKETS) for c in CROPS}
    cn = {c: 0.0 for c in CROPS}; cy = {c: 0.0 for c in CROPS}
    cw = {c: 0.0 for c in CROPS}; cu = {c: 0.0 for c in CROPS}; cf = {c: 0.0 for c in CROPS}
    an = {a: 0.0 for a in ANIMALS}; af = {a: 0.0 for a in ANIMALS}; ac = {a: 0.0 for a in ANIMALS}
    ax = {a: 0.0 for a in ANIMALS}; ay = {a: 0.0 for a in ANIMALS}; ab = {a: 0.0 for a in ANIMALS}
    au = {a: 0.0 for a in ANIMALS}
    struct_empty = free_t = locked_t = plant_t = animal_t = 0.0
    for row in f0['tiles']:
        for t in row:
            if t is None:
                free_t += 1; continue
            if not isinstance(t, dict):
                locked_t += 1; continue
            a = t.get('animal')
            if a in an:
                animal_t += 1
                an[a] += 1
                af[a] += 1.0 if t.get('fed_today') else 0.0
                ac[a] += 1.0 if t.get('cared_today') else 0.0
                ax[a] += 1.0 if t.get('fertilizer_available') else 0.0
                ay[a] += float(t.get('yield_units', 0) or 0)
                ab[a] += float(t.get('pending_care_bonus', 0) or 0)
                au[a] += float(t.get('consecutive_unfed', 0) or 0)
            elif t.get('kind') == 'PLANT':
                plant_t += 1
                c = t.get('crop')
                if c in cn:
                    cn[c] += 1
                    cy[c] += float(t.get('yield_units', 0) or 0)
                    cw[c] += 1.0 if t.get('watered_today') else 0.0
                    cu[c] += float(t.get('consecutive_unwatered', 0) or 0)
                    if float(t.get('fertilized_until_day', -1)) >= day:
                        cf[c] += 1
                    ag = day - float(t.get('planted_day', day))
                    for bi, (lo, hi) in enumerate(AGE_BUCKETS):
                        if lo <= ag <= hi:
                            cb[c][bi] += 1; break
            else:
                struct_empty += 1
    for c in CROPS:
        for bi in range(len(AGE_BUCKETS)):
            v[i] = cb[c][bi]; i += 1
    for d in (cn, cy, cw, cu, cf):
        for c in CROPS:
            v[i] = d[c]; i += 1
    for d in (an, af, ac, ax, ay, ab, au):
        for a in ANIMALS:
            v[i] = d[a]; i += 1
    v[i] = struct_empty; i += 1
    v[i] = float(len(f0.get('hands') or [])); i += 1
    v[i] = float(f0.get('hires_today', 0) or 0); i += 1
    v[i] = float(len(f0.get('unlocked_quadrants') or [])); i += 1
    v[i] = free_t; i += 1
    v[i] = locked_t; i += 1
    v[i] = plant_t; i += 1
    v[i] = animal_t; i += 1

    # --- 市场
    mk = ob.get('market') or {}
    inv = mk.get('inventory') or {}
    for it in ITEMS:
        v[i] = float(pr.get(it, 0.0)); i += 1
    for it in ITEMS:
        v[i] = float(inv.get(it, INV0)); i += 1
    for it in ITEMS:
        v[i] = float(pr.get(it, 0.0)) / BASE_PX[it]; i += 1

    shops = list((ob.get('town') or {}).get('unlocked_shops') or [])
    cnt = {s: 0.0 for s in SHOPS}
    for s in shops:
        if s in cnt:
            cnt[s] += 1
    for s in SHOPS:
        v[i] = cnt[s]; i += 1
    v[i] = float(len(shops)); i += 1
    v[i] = float(sum(MULT.get(s, 1) for s in shops)); i += 1
    for it in ITEMS:
        v[i] = float(sum(MULT.get(s, 1) for s in shops if it in MASK.get(s, ()))); i += 1
    # 单帧对手供给代理: 库存相对初值的偏移(双方净供给 − 排水的累计)与日均
    for it in ITEMS:
        v[i] = float(inv.get(it, INV0)) - INV0; i += 1
    dd = max(1.0, day + hour / 24.0)
    for it in ITEMS:
        v[i] = (float(inv.get(it, INV0)) - INV0) / dd; i += 1

    # --- 对手可见
    oan = {a: 0.0 for a in ANIMALS}; oay = {a: 0.0 for a in ANIMALS}
    ocn = {c: 0.0 for c in CROPS}; ocy = {c: 0.0 for c in CROPS}
    o_free = o_plant = o_animal = o_struct = 0.0
    for row in f1['tiles']:
        for t in row:
            if t is None:
                o_free += 1; continue
            if not isinstance(t, dict):
                continue
            a = t.get('animal')
            if a in oan:
                o_animal += 1; oan[a] += 1; oay[a] += float(t.get('yield_units', 0) or 0)
            elif t.get('kind') == 'PLANT':
                o_plant += 1
                c = t.get('crop')
                if c in ocn:
                    ocn[c] += 1; ocy[c] += float(t.get('yield_units', 0) or 0)
            else:
                o_struct += 1
    for d in (oan, oay):
        for a in ANIMALS:
            v[i] = d[a]; i += 1
    for d in (ocn, ocy):
        for c in CROPS:
            v[i] = d[c]; i += 1
    v[i] = float(len(f1.get('hands') or [])); i += 1
    v[i] = float(len(f1.get('unlocked_quadrants') or [])); i += 1
    v[i] = o_free; i += 1
    v[i] = o_plant; i += 1
    v[i] = o_animal; i += 1
    v[i] = o_struct; i += 1

    # --- 手写代理作为特征(保证 V 的表达力覆盖 tv1)
    s0, a0, c0 = _tv_parts(ob, seat, True)
    v[i] = s0 + a0 + c0; v[i + 1] = s0; v[i + 2] = a0; v[i + 3] = c0; i += 4
    s1, a1, c1 = _tv_parts(ob, 1 - seat, False)
    v[i] = a1 + c1; v[i + 1] = a1; v[i + 2] = c1; i += 3

    shed_val = sum(float(shed.get(it, 0)) * float(pr.get(it, 0.0)) for it in ITEMS)
    carr_val = sum(carr[it] * float(pr.get(it, 0.0)) for it in ITEMS)
    v[i] = shed_val; v[i + 1] = carr_val
    v[i + 2] = float(sum(shed.get(k, 0) for k in STOCK)) + float(sum(carr.values())); i += 3

    assert i == NF, (i, NF)
    return v


if __name__ == '__main__':
    import sys, os
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/home/mio/kaggriculture/tools')
    import kagsim, grand_arena as GA, time
    a = GA.load_agent('/home/mio/kaggriculture/dev/vN22a.py', 'a')
    b = GA.load_agent('/home/mio/kaggriculture/dev/vF1_r5.py', 'b')
    g = kagsim.Game(1510000)
    for t in range(24 * 12):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    ob = g.observe(0)
    x = phi(ob)
    print('NF =', NF)
    t0 = time.time()
    for _ in range(2000):
        phi(ob)
    print('phi latency %.3f ms' % ((time.time() - t0) / 2000 * 1000))
    print('tv1 =', tv1(ob), ' feature tv1_total =', x[IDX['tv1_total']])
    nz = [(NAMES[k], float(x[k])) for k in range(NF) if x[k] != 0]
    print('nonzero %d/%d' % (len(nz), NF))
    for k, val in nz:
        print('  %-24s %.3f' % (k, val))
