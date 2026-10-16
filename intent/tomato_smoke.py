# 0928 收官番茄块冒烟:指定店序, h50 与 h51t 同种子同对手, 报终局钱差、番茄块是否触发(_SE 日志)、我方番茄卖出件数
import sys, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
OPP = sys.argv[1]; seed = int(sys.argv[2]); me = int(sys.argv[3]); shops = sys.argv[4].split(','); PK2 = sys.argv[5] if len(sys.argv) > 5 else 'h51t'
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
for pk in ('h50', PK2):
    A = load('/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7%s_tet.py' % pk, 'a_' + pk); B = load(OPP, 'b_' + pk); op = 1 - me
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    for t in range(719):
        om = g.observe(me); om['step'] = t; oo = g.observe(op); oo['step'] = t
        acts = {me: A.agent(om, None), op: B.agent(oo, None)}; g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; se = (getattr(A, '_SE', {}) or {}).get(me) or {}
    print('%-5s 差 %+7.0f(我 %.0f 对手 %.0f)| 番茄块 phase %s 日志 %s | 我方卖番茄 %d 件 | 被拒 地 %d 雇 %d' % (pk, f[me]['money'] - f[op]['money'], f[me]['money'], f[op]['money'], se.get('phase'), (se.get('log') or [])[:3], g.telemetry(me)['sold_by_item'].get('TOMATO', 0), g.telemetry(me)['refused_buy_land'], g.telemetry(me)['refused_hire']))
