# R1(主尺): 12 条真实天梯对手录带, 我方席 0, 真店(kagsim 默认), 719 步. 与 plan_ab_tapes 同尺,
# 但把两侧的逐品成交量/卖出收入/花费都打出来 —— 配对钱差是双向的, 只报我方均钱会看错机制(doctrine 11).
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
ME = os.environ.get('AB_ME', 'vN30a.py')
ITEMS = ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO', 'MILK', 'WOOL', 'EGG', 'FERTILIZER')


def play(knobs, tape):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, ME), 'c'); a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    for _ in range(719):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    f = g.observe(0)['farms']; t0 = g.telemetry(0); t1 = g.telemetry(1)
    return {'me': f[0]['money'], 'op': f[1]['money'],
            'sold': t0['sold_by_item'], 'rev': t0['sell_revenue'], 'spend': t0['total_spend'],
            'prod': t0['produced_by_item'], 'disc': t0['shed_discarded_units'], 'dead': t0['sell_dead_units'],
            'osold': t1['sold_by_item'], 'orev': t1['sell_revenue']}


def main():
    variants = [('parent(mode0)', {})]
    for a_ in sys.argv[1:]:
        variants.append((a_, json.loads(a_)))
    res = {n: [play(k, tp) for tp in TAPES] for n, k in variants}
    par = res['parent(mode0)']
    hdr = '%-46s %8s %8s %8s | %9s %6s | %8s %8s %8s' % ('变体', '我方钱', '对手钱', 'Δ钱差', 'Δ差vs父', '配对正', 'Δ我方钱', 'Δ对手钱', '卖件')
    print(hdr); print('-' * len(hdr))
    for n, _ in variants:
        r = res[n]
        d = [x['me'] - x['op'] for x in r]; dp = [x['me'] - x['op'] for x in par]
        dd = [u - v for u, v in zip(d, dp)]
        se = st.stdev(dd) / len(dd) ** 0.5 if len(dd) > 1 and n != 'parent(mode0)' else 0.0
        print('%-46s %8.0f %8.0f %8.0f | %+6.0f±%-4.0f %3d/%2d | %+8.0f %+8.0f %8.0f' % (
            n[:46], st.mean(x['me'] for x in r), st.mean(x['op'] for x in r), st.mean(d), st.mean(dd), se,
            sum(1 for x in dd if x > 0), len(dd),
            st.mean(x['me'] for x in r) - st.mean(x['me'] for x in par),
            st.mean(x['op'] for x in r) - st.mean(x['op'] for x in par),
            st.mean(sum(x['sold'].values()) for x in r)))
    print()
    print('%-46s %s' % ('我方逐品卖出件数(Δ vs 父)', ' '.join('%9s' % i[:8] for i in ITEMS)))
    for n, _ in variants:
        r = res[n]
        print('%-46s %s' % (n[:46], ' '.join('%+9.1f' % (st.mean(x['sold'].get(i, 0) for x in r) - st.mean(x['sold'].get(i, 0) for x in par)) for i in ITEMS)))
    print()
    print('%-46s %s' % ('对手逐品卖出件数(Δ vs 父)', ' '.join('%9s' % i[:8] for i in ITEMS)))
    for n, _ in variants:
        r = res[n]
        print('%-46s %s' % (n[:46], ' '.join('%+9.1f' % (st.mean(x['osold'].get(i, 0) for x in r) - st.mean(x['osold'].get(i, 0) for x in par)) for i in ITEMS)))
    print()
    print('%-46s %9s %9s %9s %9s %9s %9s %9s' % ('收支与产量', '卖收入', '总花费', '对手卖收', '产麦', '产瓜', '产莓', '仓丢弃'))
    for n, _ in variants:
        r = res[n]
        print('%-46s %9.0f %9.0f %9.0f %9.1f %9.1f %9.1f %9.1f' % (
            n[:46], st.mean(x['rev'] for x in r), st.mean(x['spend'] for x in r), st.mean(x['orev'] for x in r),
            st.mean(x['prod'].get('WHEAT', 0) for x in r), st.mean(x['prod'].get('MELON', 0) for x in r),
            st.mean(x['prod'].get('STRAWBERRY', 0) for x in r), st.mean(x['disc'] for x in r)))
    json.dump({k: v for k, v in res.items()}, open('/mnt/d/kaggle/kaggriculture/executor_lab/r1_last.json', 'w'))


main()
