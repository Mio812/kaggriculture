# 0928 诊断:番茄块 10 格逐日状态(第 23 小时):作物 / 产量 / 当天浇过 / 施肥到期 / 连续未浇;仓里番茄 / 已卖番茄
import sys, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PK, OPP, seed, me, shops = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5].split(',')
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
A = load(PK, 'a'); B = load(OPP, 'b'); op = 1 - me
kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
T = A._se_tiles()
for t in range(719):
    om = g.observe(me); om['step'] = t; oo = g.observe(op); oo['step'] = t
    a = A.agent(om, None); b = B.agent(oo, None)
    if t >= 18 * 24 and t % 24 in (6, 23):
        tl = om['farms'][me]['tiles']; row = []
        for (x, y) in T:
            c = tl[y][x]
            row.append('-' if not isinstance(c, dict) else ('%s%d%s%s' % (c.get('crop', c.get('kind', '?'))[:1], int(c.get('yield_units', 0) or 0), 'w' if c.get('watered_today') else '', ('f%d' % c['fertilized_until_day']) if c.get('fertilized_until_day', -1) not in (-1, None) else '')))
        sh = (om.get('private') or {}).get('shed') or {}
        print('d%d h%d 格: %s | 仓番茄 %s 仓肥 %s | 已卖番茄 %d' % (t // 24, t % 24, ' '.join(row), sh.get('TOMATO'), sh.get('FERTILIZER'), g.telemetry(me)['sold_by_item'].get('TOMATO', 0)))
    acts = {me: a, op: b}; g.step(acts[0], acts[1])
