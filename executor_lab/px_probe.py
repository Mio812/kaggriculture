# 机制探针: 同一条录带下, 父版本 vs 变体的共享市场逐日价格/库存, 以及双方逐品成交量.
# 目的: 解释「对手成交件数一件没变, 收入却 +7.5k」= 价格效应, 找出是哪个品.
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
ITEMS = ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO', 'MILK', 'WOOL', 'EGG', 'FERTILIZER')
ME = os.environ.get('AB_ME', 'vN30a.py')
NT = int(os.environ.get('NT', '4'))


def play(knobs, tape):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, ME), 'c'); a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    px = {i: [] for i in ITEMS}; iv = {i: [] for i in ITEMS}
    for t in range(719):
        o = g.observe(0)
        if t % 24 == 12:
            m = o['market']
            for i in ITEMS:
                px[i].append(float(m['prices'].get(i, 0))); iv[i].append(float(m['inventory'].get(i, 0)))
        g.step(a.agent(o), b.agent(g.observe(1)))
    t0 = g.telemetry(0); t1 = g.telemetry(1)
    return {'px': px, 'iv': iv, 'sold': t0['sold_by_item'], 'osold': t1['sold_by_item'],
            'orev': t1['sell_revenue'], 'rev': t0['sell_revenue'],
            'me': g.observe(0)['farms'][0]['money'], 'op': g.observe(0)['farms'][1]['money']}


def main():
    knobs = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {'sched_mode': 1, 'sm_chain': 0, 'sm_labor': 0, 'sm_reserve': 0}
    A = [play({}, tp) for tp in TAPES[:NT]]
    B = [play(knobs, tp) for tp in TAPES[:NT]]
    print('变体 = %s   (%d 条带)' % (knobs, NT))
    print('%-12s %10s %10s %10s %10s %10s %10s' % ('品', '父均价', '变体均价', 'Δ价%', '对手卖件', '我方卖件', 'Δ我方卖件'))
    for i in ITEMS:
        pa = st.mean(v for r in A for v in r['px'][i]); pb = st.mean(v for r in B for v in r['px'][i])
        oa = st.mean(r['osold'].get(i, 0) for r in A); ob = st.mean(r['osold'].get(i, 0) for r in B)
        ma = st.mean(r['sold'].get(i, 0) for r in A); mb = st.mean(r['sold'].get(i, 0) for r in B)
        print('%-12s %10.1f %10.1f %+9.1f%% %10.1f %10.1f %+10.1f  [对手Δ件 %+.1f  对手价效应 %+.0f]' % (
            i, pa, pb, 100 * (pb - pa) / max(1e-9, pa), oa, mb, mb - ma, ob - oa, oa * (pb - pa)))
    print('我方钱 %.0f -> %.0f | 对手钱 %.0f -> %.0f | 我方卖收 %.0f -> %.0f | 对手卖收 %.0f -> %.0f' % (
        st.mean(r['me'] for r in A), st.mean(r['me'] for r in B), st.mean(r['op'] for r in A), st.mean(r['op'] for r in B),
        st.mean(r['rev'] for r in A), st.mean(r['rev'] for r in B), st.mean(r['orev'] for r in A), st.mean(r['orev'] for r in B)))


main()
