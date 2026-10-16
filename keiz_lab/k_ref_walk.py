# 参照臂补测: r5s4 / vN22a 的「原始 MOVE 份额」与「日界弃走」, 口径与 keiz 侧同. 只读 dev/.
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
TAPES = [t for t in TAPES if '105472346' in t or '105480369' in t]
ARMS = [('vN22a', 'vN22a.py'), ('r5s4', 'v_r5s4pkg.py')]


def run(f, tape):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, f), 'c')
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    C = collections.Counter()
    pend = {}
    ab = 0
    for t in range(719):
        d, h = divmod(t, 24)
        o = g.observe(0)
        if h == 0:
            ab += sum(pend.values()); pend = {}
        act = a.agent(o)
        for ui, u in enumerate([act.get('farmer')] + list(act.get('hands') or [])):
            if not u:
                C['PASS'] += 1; pend.pop(ui, None); continue
            k = u[0]
            if k in MOVES:
                C['MOVE'] += 1; pend[ui] = pend.get(ui, 0) + 1
            elif k == 'PASS':
                C['PASS'] += 1; pend.pop(ui, None)
            else:
                C['ACT'] += 1; C['A:' + k] += 1; pend.pop(ui, None)
        g.step(act, b.agent(g.observe(1)))
    ab += sum(pend.values())
    tl = g.telemetry(0)
    return C, ab, tl, g.observe(0)['farms'][0]['money']


print('%-8s %8s %8s %8s %8s %9s %9s' % ('臂', '单位-h', 'MOVE%', 'ACT%', 'PASS%', '日界弃走', '弃走%'))
for lb, f in ARMS:
    R = [run(f, tp) for tp in TAPES]
    C = collections.Counter()
    for c, _a, _t, _m in R:
        C.update(c)
    n = len(R)
    tot = (C['MOVE'] + C['ACT'] + C['PASS']) / n
    ab = st.mean(r[1] for r in R)
    print('%-8s %8.0f %7.1f%% %7.1f%% %7.1f%% %9.0f %8.1f%%' % (
        lb, tot, 100 * C['MOVE'] / n / tot, 100 * C['ACT'] / n / tot, 100 * C['PASS'] / n / tot, ab, 100 * ab / tot))
    print('   telemetry: 卖 %.0f 件 $%.0f 均价 %.2f | 支出 $%.0f 雇工 $%.0f | 钱 %.0f | 丢弃 %.0f 死单 %.0f' % (
        st.mean(r[2]['sold_units'] for r in R), st.mean(r[2]['sell_revenue'] for r in R),
        st.mean(r[2]['sell_revenue'] for r in R) / st.mean(r[2]['sold_units'] for r in R),
        st.mean(r[2]['total_spend'] for r in R), st.mean(r[2]['hire_paid'] for r in R),
        st.mean(r[3] for r in R), st.mean(r[2]['shed_discarded_units'] for r in R),
        st.mean(r[2]['sell_dead_units'] for r in R)))
    sold = collections.Counter(); prod = collections.Counter()
    for r in R:
        sold.update(r[2]['sold_by_item']); prod.update(r[2]['produced_by_item'])
    print('   卖: ' + ' '.join('%s %.0f' % (k[:5], v / n) for k, v in sold.most_common() if v))
    print('   产: ' + ' '.join('%s %.0f' % (k[:5], v / n) for k, v in prod.most_common() if v))
