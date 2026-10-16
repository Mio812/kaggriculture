# 0928 小麦往返冒烟:同种子同对手, h50 与 h51w 各一局, 报终局钱 / 差额 / 往返轮数 / 牛羊是否出逃
import sys, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
OPP = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 4000009; me = int(sys.argv[3]) if len(sys.argv) > 3 else 0
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
for pk in ('h50', 'h51w'):
    A = load('/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7%s_tet.py' % pk, 'a_' + pk); B = load(OPP, 'b_' + pk); op = 1 - me
    kagsim.set_shop_schedule(['BAKERY', 'YARN_STORE', 'PIZZA_SHOP', 'BAKERY', 'PET_CAFE', 'BRUNCH_SPOT', 'SMOOTHIE_SHOP', 'BAKERY']); g = kagsim.Game(seed)
    for t in range(719):
        om = g.observe(me); om['step'] = t; oo = g.observe(op); oo['step'] = t
        acts = {me: A.agent(om, None), op: B.agent(oo, None)}; g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; wp = getattr(A, '_WP', {}) or {}
    print('%-5s 我 %.0f 对手 %.0f 差 %+.0f | 往返 买 %d 次 卖 %d 次 | 遥测 我方卖麦 %d 件 买品 %s' % (pk, f[me]['money'], f[op]['money'], f[me]['money'] - f[op]['money'], len(wp.get('log') or []), wp.get('n', 0), g.telemetry(me)['sold_by_item'].get('WHEAT', 0), g.telemetry(me)['refused_buy_product']))
