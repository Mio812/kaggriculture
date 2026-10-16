# 局势轨迹: 两个我方 agent 各 vs 12 录带(真店, 席 0, 719 步), 逐日记录 市场价格(正午)、我方逐日产量/销量按品类、钱; 跨 12 城平均。
import os, sys, json, glob, statistics as st, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; MES = sys.argv[1:] or ['v_r5s4pkg.py', 'vN18c.py']
ITEMS = ['WHEAT', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER', 'TOMATO']
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
DAYS = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28]
def run(me):
    acc = collections.defaultdict(list)   # (day, key) -> values across tapes
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
        a = GA.load_agent(os.path.join(DEV, me), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
        prev = {it: 0 for it in ITEMS}; prevp = {it: 0 for it in ITEMS}; last_day = -1
        for t in range(719):
            ob = g.observe(0)
            if ob['hour'] == 12 and ob['day'] in DAYS:
                pr = ob['market']['prices']; inv = ob['market'].get('inventory', {})
                for it in ITEMS: acc[(ob['day'], 'px_' + it)].append(float(pr.get(it, 0))); acc[(ob['day'], 'inv_' + it)].append(float(inv.get(it, 0)))
                acc[(ob['day'], 'money')].append(ob['farms'][0]['money']); acc[(ob['day'], 'opp_money')].append(ob['farms'][1]['money'])
                te = g.telemetry(0)
                for it in ITEMS:
                    acc[(ob['day'], 'sold_' + it)].append(te['sold_by_item'][it] - prev[it]); acc[(ob['day'], 'prod_' + it)].append(te['produced_by_item'][it] - prevp[it])
                    prev[it] = te['sold_by_item'][it]; prevp[it] = te['produced_by_item'][it]
            g.step(a.agent(ob), b.agent(g.observe(1)))
    return acc
R = {me: run(me) for me in MES}
def row(label, key, fmt='%6.0f'):
    for me in MES:
        print('%-10s %-14s' % (me[:10], label) + ''.join(fmt % st.mean(R[me][(d, key)]) for d in DAYS))
print('%-25s' % 'day' + ''.join('%6d' % d for d in DAYS))
row('money', 'money'); row('opp_money', 'opp_money')
for it in ['MELON', 'STRAWBERRY', 'MILK', 'WOOL', 'WHEAT', 'EGG', 'FERTILIZER']:
    row('px ' + it[:6], 'px_' + it); row('sold2d ' + it[:6], 'sold_' + it); row('prod2d ' + it[:6], 'prod_' + it)
print('sold2d/prod2d = 该日与前一个采样日之间(2 天)的销量/产量; 价格为正午市场价, 跨 12 城平均')
