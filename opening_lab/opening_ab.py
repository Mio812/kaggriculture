# Opening-package A/B lab.
#   Ruler 1 (tapes): 12 real ladder opponent tapes, our seat 0, real shops, 719 steps, paired vs parent vN18c.
#   Ruler 2 (mirror): package vs unmodified parent, seeds 1510000..1560000, BOTH seats -> 12 games.
# A variant spec is {"name":..., "P":{static _P overrides}, "PD":{"<day>":{_P overrides applied at that day's start}},
#                    "HERD_TOT":{"<day>": total_animal_slots}}
# Usage: python opening_ab.py specs.json [tapes|mirror|both]
import os, sys, json, glob, statistics as st, multiprocessing as mp

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
DEV = '/home/mio/kaggriculture/dev'
AGENT = os.path.join(DEV, 'vN18c.py')
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
MIRROR_SEEDS = [1510000, 1520000, 1530000, 1540000, 1550000, 1560000]
SNAP_DAYS = (0, 3, 5, 7, 10, 14, 20)


def _counts(f):
    c = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0, 'PLANT': 0}
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('animal') in c: c[t['animal']] += 1
                elif t.get('kind') == 'PLANT': c['PLANT'] += 1
    return c


def _mk(spec, tag):
    import grand_arena as GA
    m = GA.load_agent(AGENT, tag)
    m._P.update(spec.get('P') or {})
    ht = spec.get('HERD_TOT')
    if ht:
        m._HERD_TOT.clear(); m._HERD_TOT.update({int(k): int(v) for k, v in ht.items()})
    return m


def _apply_day(m, spec, day):
    pd = spec.get('PD') or {}
    row = pd.get(str(day)) or pd.get(day)
    if row: m._P.update(row)


def _run(job):
    """job = (kind, spec, opp_spec_or_tape, seed_or_none, seat)"""
    kind, spec, other, seed, seat = job
    import kagsim, grand_arena as GA
    if kind == 'tape':
        os.environ['TAPE_FILE'] = other
        seed = json.load(open(other))['seed']
        a = _mk(spec, 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    else:
        a = _mk(spec, 'c'); b = _mk(other, 'o')          # other = parent spec (or any agent spec)
    g = kagsim.Game(seed)
    me, op = (0, 1) if seat == 0 else (1, 0)
    snaps = {}
    for t in range(719):
        d, h = t // 24, t % 24
        if h == 0:
            _apply_day(a, spec, d)
            if kind != 'tape': _apply_day(b, other, d)
        if h == 12 and d in SNAP_DAYS:
            o = g.observe(me); fs = o['farms']
            cm, co = _counts(fs[me]), _counts(fs[op])
            snaps[d] = (cm['COW'], cm['SHEEP'], cm['GOOSE'], cm['PLANT'], len(fs[me]['hands']), fs[me]['money'],
                        co['COW'], co['SHEEP'], co['GOOSE'], co['PLANT'], len(fs[op]['hands']), fs[op]['money'])
        o0 = g.observe(0); o1 = g.observe(1)
        if seat == 0: g.step(a.agent(o0), b.agent(o1))
        else:         g.step(b.agent(o0), a.agent(o1))
    fs = g.observe(me)['farms']
    tl = g.telemetry(me)
    s = tl['sold_by_item']
    return {'me': fs[me]['money'], 'op': fs[op]['money'], 'snaps': snaps,
            'sold': {k: s.get(k, 0) for k in ('MILK', 'WOOL', 'EGG', 'TOMATO', 'FERTILIZER', 'STRAWBERRY', 'MELON', 'WHEAT')},
            'units': tl['sold_units'], 'spend': tl['total_spend'], 'rev': tl['sell_revenue'],
            'ref_animal': tl.get('refused_buy_animal', 0), 'ref_seed': tl.get('refused_buy_seed', 0),
            'ref_prod': tl.get('refused_buy_product', 0), 'ref_hire': tl.get('refused_hire', 0),
            'ref_land': tl.get('refused_buy_land', 0), 'disc': tl.get('shed_discarded_units', 0)}


def main():
    specs = json.load(open(sys.argv[1]))
    which = sys.argv[2] if len(sys.argv) > 2 else 'both'
    parent = {'name': 'parent', 'P': {}}
    allv = [parent] + [s for s in specs if s['name'] != 'parent']
    jobs, key = [], []
    if which in ('tapes', 'both'):
        for v in allv:
            for tp in TAPES:
                jobs.append(('tape', v, tp, None, 0)); key.append(('T', v['name'], tp))
    if which in ('mirror', 'both'):
        for v in allv[1:]:
            for sd in MIRROR_SEEDS:
                for seat in (0, 1):
                    jobs.append(('mir', v, parent, sd, seat)); key.append(('M', v['name'], '%d/%d' % (sd, seat)))
    with mp.Pool(4) as pool:
        out = pool.map(_run, jobs, chunksize=1)
    R = {}
    for k, r in zip(key, out): R.setdefault((k[0], k[1]), []).append(r)
    json.dump({'%s|%s' % k: v for k, v in R.items()}, open('/mnt/d/kaggle/kaggriculture/opening_lab/last_run.json', 'w'))

    if which in ('tapes', 'both'):
        par = R[('T', 'parent')]
        print('=== RULER 1: 12 ladder tapes (seat 0, real shops, 719 steps), paired vs parent ===')
        print('%-14s %8s %9s %4s | %9s %7s | %5s %5s %5s %5s %5s %5s %6s | %7s %6s' % (
            'variant', 'our$', 'd(me-op)', 'W', 'dd vs par', 'SE', 'milk', 'wool', 'egg', 'tom', 'fert', 'straw', 'units', 'spend', 'refA'))
        for v in allv:
            r = R[('T', v['name'])]
            d = [x['me'] - x['op'] for x in r]; dp = [x['me'] - x['op'] for x in par]
            dd = [i - j for i, j in zip(d, dp)]
            se = st.stdev(dd) / len(dd) ** 0.5 if v['name'] != 'parent' else 0.0
            print('%-14s %8.0f %+9.0f %2d/%-2d| %+9.0f %6.0f | %5.0f %5.0f %5.0f %5.0f %5.0f %5.0f %6.0f | %7.0f %6.1f  pos=%d/%d' % (
                v['name'], st.mean(x['me'] for x in r), st.mean(d), sum(1 for x in d if x > 0), len(d),
                st.mean(dd), se,
                st.mean(x['sold']['MILK'] for x in r), st.mean(x['sold']['WOOL'] for x in r), st.mean(x['sold']['EGG'] for x in r),
                st.mean(x['sold']['TOMATO'] for x in r), st.mean(x['sold']['FERTILIZER'] for x in r), st.mean(x['sold']['STRAWBERRY'] for x in r),
                st.mean(x['units'] for x in r), st.mean(x['spend'] for x in r), st.mean(x['ref_animal'] for x in r),
                sum(1 for x in dd if x > 0), len(dd)))
        print()
        print('--- schedule check (mean over 12 tapes, noon): ours cow/sheep/goose plants hands $ || theirs ---')
        for v in allv:
            r = R[('T', v['name'])]
            print('%-14s ' % v['name'] + ' | '.join(
                'd%-2d %.1f/%.1f/%.1f p%.0f h%.1f $%.0f' % (d, st.mean(x['snaps'][d][0] for x in r), st.mean(x['snaps'][d][1] for x in r),
                                                            st.mean(x['snaps'][d][2] for x in r), st.mean(x['snaps'][d][3] for x in r),
                                                            st.mean(x['snaps'][d][4] for x in r), st.mean(x['snaps'][d][5] for x in r))
                for d in SNAP_DAYS))
        print('%-14s ' % 'THEM(tapes)' + ' | '.join(
            'd%-2d %.1f/%.1f/%.1f p%.0f h%.1f $%.0f' % (d, st.mean(x['snaps'][d][6] for x in par), st.mean(x['snaps'][d][7] for x in par),
                                                        st.mean(x['snaps'][d][8] for x in par), st.mean(x['snaps'][d][9] for x in par),
                                                        st.mean(x['snaps'][d][10] for x in par), st.mean(x['snaps'][d][11] for x in par))
            for d in SNAP_DAYS))
    if which in ('mirror', 'both'):
        print()
        print('=== RULER 2: mirror vs unmodified parent, seeds 1510000..1560000, both seats (12 games) ===')
        print('%-14s %6s %10s %8s %9s %9s' % ('variant', 'W/12', 'mean d$', 'SE', 'our$', 'parent$'))
        for v in allv[1:]:
            r = R[('M', v['name'])]
            d = [x['me'] - x['op'] for x in r]
            print('%-14s %2d/%-3d %+10.0f %8.0f %9.0f %9.0f' % (
                v['name'], sum(1 for x in d if x > 0), len(d), st.mean(d), st.stdev(d) / len(d) ** 0.5,
                st.mean(x['me'] for x in r), st.mean(x['op'] for x in r)))


if __name__ == '__main__':
    main()
