# 第三轮(0905): ① 修正 C2(钉店序必须在整段续跑期间保持) ② 对手卖单能否从连续观测精确反推(库存差 − 我方成交 + 排水)
import os, sys, copy, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
SEED = 1510000; ME, OPP = 'vN18a.py', 'v_pk58.py'
ITEMS = ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL','FERTILIZER')
MASK = {'BAKERY': ('EGG','WHEAT'), 'BRUNCH_SPOT': ('EGG','WHEAT','STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT','CARROT','TOMATO','STRAWBERRY'),
        'ICE_CREAM_SHOP': ('STRAWBERRY','MILK','WHEAT'), 'PET_CAFE': ('CARROT',), 'PIZZA_SHOP': ('MILK','TOMATO','WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY','MILK'), 'YARN_STORE': ('WOOL',)}
MULT = {'PET_CAFE': 2, 'YARN_STORE': 2}

a = GA.load_agent(os.path.join(GA.DEV, ME), 'a'); b = GA.load_agent(os.path.join(GA.DEV, OPP), 'b'); g = kagsim.Game(SEED)
acts = []; money = []; snaps = {}; obs_seq = []
for t in range(719):
    o0 = g.observe(0); o1 = g.observe(1)
    obs_seq.append(copy.deepcopy(o0))
    if t in (120, 360): snaps[t] = (copy.deepcopy(o0), copy.deepcopy(o1.get('private')))
    A = a.agent(o0); B = b.agent(o1); acts.append((A, B)); f = o0['farms']; money.append((f[0]['money'], f[1]['money'])); g.step(A, B)
f = g.observe(0)['farms']; money.append((f[0]['money'], f[1]['money'])); obs_seq.append(copy.deepcopy(g.observe(0)))
true_shops = list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])
tel1 = g.telemetry(1)
print('参照终局 我方 %.0f 对手 %.0f' % (money[-1][0], money[-1][1]))

print('=== ① C2 修正: 钉住真店序贯穿续跑')
for t0, (obs0, opp_priv) in sorted(snaps.items()):
    kagsim.set_shop_schedule(true_shops)
    g2 = kagsim.Game(SEED); g2.set_state(obs0, 0, 12345, opp_priv)
    for t in range(t0, 719): g2.step(*acts[t])
    kagsim.set_shop_schedule([])
    f = g2.observe(0)['farms']
    print('   t0=%d 错seed+钉店序(贯穿): 终局 我方 %.0f (Δ%+.0f) 对手 %.0f (Δ%+.0f) | 店序 %s' % (t0, f[0]['money'], f[0]['money'] - money[-1][0], f[1]['money'], f[1]['money'] - money[-1][1], '一致' if list((g2.observe(0).get('town') or {}).get('unlocked_shops') or []) == true_shops else '不一致'))

print('=== ② 对手成交是否可从连续观测反推: inferred = Δ库存 + 排水(t) − 我方有效成交(t)')
inferred = collections.Counter(); ours_exec = collections.Counter()
for t in range(719):
    o = obs_seq[t]; o2 = obs_seq[t + 1]
    inv1 = o['market']['inventory']; inv2 = o2['market']['inventory']; pr = o['market']['prices']
    shops = list((o.get('town') or {}).get('unlocked_shops') or [])
    A = acts[t][0]
    for it in ITEMS:
        drain = 0
        if t % 4 == 0: drain += sum(MULT.get(s, 1) for s in shops if it in MASK.get(s, ()))
        if t % 24 == 0 and it != 'FERTILIZER': drain += 1
        mine = 0
        for od in (A.get('market') or []):
            if isinstance(od, (list, tuple)) and len(od) > 2 and str(od[0]).upper() == 'SELL' and str(od[1]) == it: mine += od[2] if isinstance(od[2], (int, float)) else 0
            if isinstance(od, (list, tuple)) and len(od) > 2 and str(od[0]).upper() == 'BUY_PRODUCT' and str(od[1]) == it: mine -= od[2] if isinstance(od[2], (int, float)) else 0
        # 我方挂单未必全成交(仓空/钱不够), 近似用挂单; 价格为 $1 的成交不加库存
        if float(pr.get(it, 0)) <= 1.0: mine = min(mine, 0)
        inferred[it] += (float(inv2.get(it, 0)) - float(inv1.get(it, 0))) + drain - mine
        ours_exec[it] += mine
sold1 = tel1.get('sold_by_item') or {}
print('   %-11s %10s %10s %8s' % ('商品', '反推对手净卖', '对手实际卖', '差'))
for it in ITEMS:
    print('   %-11s %10.0f %10.0f %+8.0f' % (it, inferred[it], sold1.get(it, 0), inferred[it] - sold1.get(it, 0)))
print('   (差 = 反推 − 遥测成交; 含对手买入与 $1 成交两项系统差, 排水公式来自引擎 SHOP_MASK/MULT)')
