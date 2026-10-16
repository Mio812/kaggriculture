# set_state 第二轮(0905): 在线规划里对手与 RNG 该怎么建模
#   C2) 全状态 + 错 seed + 用 set_shop_schedule 钉住真实店序  => C 的误差有多少是开店抽签、多少是草
#   D)  对手 private 不可见 => 给对手仓塞满存货 + 其单位动作全 PASS + 保留其录下的市场单  => 「对手 = 外生供给」模型的误差
#   E)  D 但对手市场单也去掉(纯无对手)                          => 对照: 忽略对手的误差(应≈+57k 那个量级)
import os, sys, copy
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
SEED = 1510000; ME, OPP = 'vN18a.py', 'v_pk58.py'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}

a = GA.load_agent(os.path.join(GA.DEV, ME), 'a'); b = GA.load_agent(os.path.join(GA.DEV, OPP), 'b'); g = kagsim.Game(SEED)
acts = []; money = []; snaps = {}
for t in range(719):
    o0 = g.observe(0); o1 = g.observe(1)
    if t in (120, 360): snaps[t] = (copy.deepcopy(o0), copy.deepcopy(o1.get('private')))
    A = a.agent(o0); B = b.agent(o1); acts.append((A, B)); f = o0['farms']; money.append((f[0]['money'], f[1]['money'])); g.step(A, B)
f = g.observe(0)['farms']; money.append((f[0]['money'], f[1]['money']))
true_shops = list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])
print('参照终局 我方 %.0f 对手 %.0f | 真实店序 %s' % (money[-1][0], money[-1][1], true_shops))

def run(t0, obs0, opp_priv, seed_hint, opp_mode, pin_shops):
    if pin_shops: kagsim.set_shop_schedule(true_shops)
    g2 = kagsim.Game(SEED); g2.set_state(obs0, 0, seed_hint, opp_priv)
    if pin_shops: kagsim.set_shop_schedule([])
    for t in range(t0, 719):
        A, B = acts[t]
        if opp_mode == 'market_only': B = {'farmer': ['PASS'], 'hands': [], 'market': B.get('market') or []}
        elif opp_mode == 'none': B = PASS
        g2.step(A, B)
    f = g2.observe(0)['farms']; return f[0]['money'], f[1]['money']

for t0, (obs0, opp_priv) in sorted(snaps.items()):
    print('-- 重建点 step %d' % t0)
    fat = {'shed': {k: 1000 for k in ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL','FERTILIZER')}, 'seeds': {}, 'inventories': []}
    for label, kw in (('A  全状态+真seed(对照)', dict(opp_priv=opp_priv, seed_hint=SEED, opp_mode='full', pin_shops=False)),
                      ('C2 错seed+钉住真店序', dict(opp_priv=opp_priv, seed_hint=12345, opp_mode='full', pin_shops=True)),
                      ('D  对手=外生供给(仓塞满+单位PASS+保留其卖单)', dict(opp_priv=fat, seed_hint=SEED, opp_mode='market_only', pin_shops=False)),
                      ('E  无对手(忽略其卖单)', dict(opp_priv=None, seed_hint=SEED, opp_mode='none', pin_shops=False))):
        m = run(t0, obs0, **kw)
        print('   %-42s 终局 我方 %.0f (Δ%+.0f)' % (label, m[0], m[0] - money[-1][0]))
