# 0927 验证:对手开局的小麦倒卖是否让我方第 1 天买不够饲料 ⇒ 第 48 步牛出逃。我方包 vs 对手, 记我方第 0-50 步 钱 / 仓里小麦 / 牛数 / 小麦价 / 市场小麦存量。
import sys, json, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
OUR, OPP = sys.argv[1], sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 4000009; me = int(sys.argv[4]) if len(sys.argv) > 4 else 0
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = load(OUR, 'ours'); B = load(OPP, 'opp'); op = 1 - me
kagsim.set_shop_schedule(['BAKERY', 'YARN_STORE', 'PIZZA_SHOP', 'BAKERY', 'PET_CAFE', 'BRUNCH_SPOT', 'SMOOTHIE_SHOP', 'BAKERY']); g = kagsim.Game(seed)
def cows(o, s): return sum(1 for row in o['farms'][s]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'COW')
for t in range(60):
    om = g.observe(me); om['step'] = t; oo = g.observe(op); oo['step'] = t
    am = A.agent(om, None); ao = B.agent(oo, None)
    if t < 50 and (t < 30 or t in (40, 46, 47, 48, 49)):
        sh = (om.get('private') or {}).get('shed') or {}
        print('步 %2d 我方钱 %6.0f 仓麦 %3s 牛 %d | 对手牛 %d | 麦价 %s 市场麦存 %s | 我方市场单 %s' % (t, om['farms'][me]['money'], sh.get('WHEAT'), cows(om, me), cows(om, op), om['market']['prices'].get('WHEAT'), om['market']['inventory'].get('WHEAT'), am.get('market')))
    acts = {me: am, op: ao}; g.step(acts[0], acts[1])
