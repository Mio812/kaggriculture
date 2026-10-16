# 两个我方 agent 各 vs 12 真实录带(真店, 席 0, 719 步), 比较终局 telemetry: 产量/销量按品类、收入、支出、雇工、丢弃、单价。用于把「经济差」落到品类与开支上。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; MES = sys.argv[1:] or ['v_r5s4pkg.py', 'vN18c.py']
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
def run(me):
    out = []
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
        a = GA.load_agent(os.path.join(DEV, me), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
        cows = []
        for t in range(719):
            ob = g.observe(0)
            if ob['hour'] == 12 and ob['day'] in (3, 7, 10, 14):
                c = sum(1 for row in ob['farms'][0]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'COW'); s = sum(1 for row in ob['farms'][0]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'SHEEP'); cows.append((ob['day'], c, s, round(ob['farms'][0]['money'])))
            g.step(a.agent(ob), b.agent(g.observe(1)))
        f = g.observe(0)['farms']; te = g.telemetry(0); te['money'] = f[0]['money']; te['opp_money'] = f[1]['money']; te['herd'] = cows; out.append(te)
    return out
R = {me: run(me) for me in MES}
print('%-14s' % '' + ''.join('%14s' % me[:13] for me in MES))
for k in ('money', 'opp_money', 'sell_revenue', 'total_spend', 'hire_paid', 'sold_units', 'shed_discarded_units'):
    print('%-14s' % k + ''.join('%14.0f' % st.mean(x[k] for x in R[me]) for me in MES))
print('%-14s' % '单价' + ''.join('%14.1f' % st.mean(x['sell_revenue'] / max(1, x['sold_units']) for x in R[me]) for me in MES))
for it in ITEMS:
    print('%-14s' % ('产/销 ' + it[:6]) + ''.join('%7.0f/%6.0f' % (st.mean(x['produced_by_item'][it] for x in R[me]), st.mean(x['sold_by_item'][it] for x in R[me])) for me in MES))
for me in MES:
    hs = R[me][0]['herd']; days = [h[0] for h in hs]
    print('%-14s 牛/羊/钱 @day %s: %s' % (me[:13], days, ' | '.join('%d/%d/$%d' % (round(st.mean(x['herd'][i][1] for x in R[me])), round(st.mean(x['herd'][i][2] for x in R[me])), round(st.mean(x['herd'][i][3] for x in R[me]))) for i in range(len(days)))))
