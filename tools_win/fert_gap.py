# 收肥缺口: 每日终点(h23)有多少畜栏格 fertilizer_available 未被收(= 当天产出未收), 与我方 COLLECT 次数、肥料产量对照; vN22a vs 12 录带(真店)。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; ME = os.environ.get('AB_ME', 'vN22a.py')
res = []
for tp in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json')):
    os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
    a = GA.load_agent(os.path.join(DEV, ME), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    uncollected_days = 0; animal_days = 0
    for t in range(719):
        ob = g.observe(0)
        if ob['hour'] == 23:
            for row in ob['farms'][0]['tiles']:
                for x in row:
                    if isinstance(x, dict) and x.get('animal'):
                        animal_days += 1
                        if x.get('fertilizer_available'): uncollected_days += 1
        g.step(a.agent(ob), b.agent(g.observe(1)))
    te = g.telemetry(0)
    res.append((uncollected_days, animal_days, te['produced_by_item']['FERTILIZER'], te['sold_by_item']['FERTILIZER']))
print('%s vs 12 录带: 日终未收肥的畜栏格·天 均 %.1f / 畜栏格·天 %.1f (%.1f%%) | 肥产 %.0f 卖 %.0f' % (ME, st.mean(r[0] for r in res), st.mean(r[1] for r in res), 100*st.mean(r[0] for r in res)/max(1,st.mean(r[1] for r in res)), st.mean(r[2] for r in res), st.mean(r[3] for r in res)))
