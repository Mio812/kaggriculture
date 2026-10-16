# 增奶变体 vs 父版本: 双方奶的成交量/收入(telemetry)与正午奶价路径; 2 录带。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
VAR = {'herd_shop_mode': 0, 'cap_cow': 9, 'cap_sheep': 6, 'herd_scale': 1.3}
for tp in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[2:4]:
    os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
    out = {}
    for label, knobs in (('parent', {}), ('milk+', VAR)):
        a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'c'); a._P.update(knobs); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
        px = []; sold_me = []; sold_op = []; prev_me = prev_op = 0
        for t in range(719):
            ob = g.observe(0)
            if ob['hour'] == 0 and ob['day'] % 3 == 0:
                px.append(round(float(ob['market']['prices']['MILK'])))
            g.step(a.agent(ob), b.agent(g.observe(1)))
            if ob['hour'] == 23:
                m = g.telemetry(0)['sold_by_item']['MILK']; o = g.telemetry(1)['sold_by_item']['MILK']; sold_me.append(m - prev_me); sold_op.append(o - prev_op); prev_me, prev_op = m, o
        t0, t1 = g.telemetry(0), g.telemetry(1); f = g.observe(0)['farms']
        out[label] = dict(me=f[0]['money'], op=f[1]['money'], me_milk=t0['sold_by_item']['MILK'], op_milk=t1['sold_by_item']['MILK'], me_rev=t0['sell_revenue'], op_rev=t1['sell_revenue'], op_disc=t1['shed_discarded_units'], me_disc=t0['shed_discarded_units'], px=px, me_daily=sold_me, op_daily=sold_op)
    print('== tape', os.path.basename(tp), 'seed', seed)
    for label in ('parent', 'milk+'):
        o = out[label]; print('  %-7s 我方钱 %6.0f 对手钱 %6.0f | 奶成交 我 %3d 对 %3d | 收入 我 %6.0f 对 %6.0f | 丢弃 我 %d 对 %d' % (label, o['me'], o['op'], o['me_milk'], o['op_milk'], o['me_rev'], o['op_rev'], o['me_disc'], o['op_disc']))
        print('           奶价@h0 每3日:', o['px']); print('           我方日售奶:', o['me_daily']); print('           对手日售奶:', o['op_daily'])
