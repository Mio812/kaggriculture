# d9-d11 逐小时: 甜瓜 产/卖 累计、仓里与背包里的甜瓜、市场甜瓜价与库存、双方钱。两个我方 agent 各 vs 同一条录带。
import os, sys, json, glob
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; MES = ['v_r5s4pkg.py', 'vN18c.py']
tp = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[2]; os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
print('tape', os.path.basename(tp), 'seed', seed)
for me in MES:
    a = GA.load_agent(os.path.join(DEV, me), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    print('== %s ==  (day.hour: 产累计/卖累计 | 仓甜瓜 背包甜瓜 | 瓜价 瓜库存 | 我钱 对手钱)' % me)
    for t in range(719):
        ob = g.observe(0)
        if 9 <= ob['day'] <= 11 and ob['hour'] % 3 == 0:
            te = g.telemetry(0); priv = ob.get('private') or {}; shed = (priv.get('shed') or {}).get('MELON', 0); carried = sum(inv.get('MELON', 0) for inv in (priv.get('inventories') or []))
            mk = ob['market']; print('  %2d.%02d: %3d/%3d | %3d %3d | %4.0f %5.0f | %6.0f %6.0f' % (ob['day'], ob['hour'], te['produced_by_item']['MELON'], te['sold_by_item']['MELON'], shed, carried, float(mk['prices']['MELON']), float((mk.get('inventory') or {}).get('MELON', 0)), ob['farms'][0]['money'], ob['farms'][1]['money']))
        g.step(a.agent(ob), b.agent(g.observe(1)))
