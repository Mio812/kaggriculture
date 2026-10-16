# TASK A harness: 3 rulers x N variants, paired vs parent (vN18c, no knobs), plus melon-hour telemetry.
#   R1 tapes   : 12 ladder tapes, seat 0, real shops, 719 steps
#   R2 publics : v_pk58 / v48_agent / v_ik x seeds 1510000,1520000,1530000 x both seats = 18 games
#   R3 mirror  : vs unmodified vN18c, seeds 1510000..1560000 x both seats = 12 games (veto gate only)
# Spec: {"name":.., "agent":"vN21_drop.py"|omit, "P":{..}, "PD":{"<day>":{..}}, "HERD_TOT":{..}}
import os, sys, json, glob, statistics as st, multiprocessing as mp

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
PUBS = ['v_pk58.py', 'v48_agent.py', 'v_ik.py']
PUB_SEEDS = [1510000, 1520000, 1530000]
MIR_SEEDS = [1510000, 1520000, 1530000, 1540000, 1550000, 1560000]
MHOURS = (9, 12, 15, 18, 23)


def _mk(spec, tag):
    import grand_arena as GA
    m = GA.load_agent(os.path.join(DEV, spec.get('agent', 'vN18c.py')), tag)
    m._P.update(spec.get('P') or {})
    m._V.update(spec.get('V') or {})
    ht = spec.get('HERD_TOT')
    if ht: m._HERD_TOT.clear(); m._HERD_TOT.update({int(k): int(v) for k, v in ht.items()})
    return m


def _run(job):
    kind, spec, other, seed, seat = job
    import kagsim, grand_arena as GA
    if kind == 'tape':
        os.environ['TAPE_FILE'] = other
        seed = json.load(open(other))['seed']
        a = _mk(spec, 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    elif kind == 'pub':
        a = _mk(spec, 'c'); b = GA.load_agent(os.path.join(DEV, other), 'o')
    else:
        a = _mk(spec, 'c'); b = _mk(other, 'o')
    g = kagsim.Game(seed)
    me, op = (0, 1) if seat == 0 else (1, 0)
    mrev = srev = 0.0; carried_h = 0; nd = np_ = nw = na = 0
    _SEL = ('MILK','WOOL','EGG','STRAWBERRY','MELON','TOMATO')
    _MOV = ('NORTH','SOUTH','EAST','WEST')
    msold = {}
    prev = 0; prevs = 0
    for t in range(719):
        d, h = t // 24, t % 24
        if h == 0:
            row = (spec.get('PD') or {}).get(str(d))
            if row: a._P.update(row)
        o0 = g.observe(0); o1 = g.observe(1)
        omine = o0 if me == 0 else o1
        px = (omine.get('market') or {}).get('prices') or {}
        pm, ps = float(px.get('MELON', 0)), float(px.get('STRAWBERRY', 0))
        carried_h += sum(iv.get(k, 0) for iv in (omine['private'].get('inventories') or [{}]) for k in _SEL)
        ac = a.agent(omine); bc = b.agent(o1 if me == 0 else o0)
        for u in [ac.get('farmer')] + list(ac.get('hands') or []):
            if not u: continue
            na += 1
            if u[0] in _MOV: nw += 1
            elif u[0] == 'DROP': nd += 1
            elif u[0] == 'PLACE': np_ += 1
        g.step(ac, bc) if me == 0 else g.step(bc, ac)
        sb = g.telemetry(me)['sold_by_item']
        cm, cs = sb.get('MELON', 0), sb.get('STRAWBERRY', 0)
        mrev += (cm - prev) * pm; srev += (cs - prevs) * ps
        prev, prevs = cm, cs
        if d == 10 and h in MHOURS: msold[h] = cm
    fs = g.observe(me)['farms']
    tl = g.telemetry(me); s = tl['sold_by_item']
    return {'me': fs[me]['money'], 'op': fs[op]['money'], 'msold': msold, 'mrev': mrev, 'srev': srev,
            'sold': {k: s.get(k, 0) for k in ('MILK', 'WOOL', 'EGG', 'TOMATO', 'FERTILIZER', 'STRAWBERRY', 'MELON', 'WHEAT')},
            'hold': carried_h, 'nd': nd, 'np': np_, 'wf': nw / max(1, na), 'units': tl['sold_units'], 'rev': tl['sell_revenue'], 'spend': tl['total_spend'], 'disc': tl.get('shed_discarded_units', 0)}


def main():
    specs = json.load(open(sys.argv[1]))
    which = sys.argv[2] if len(sys.argv) > 2 else 'all'
    parent = {'name': 'parent', 'P': {}}
    allv = [parent] + [s for s in specs if s['name'] != 'parent']
    jobs, key = [], []
    if which in ('all', 'tapes'):
        for v in allv:
            for tp in TAPES: jobs.append(('tape', v, tp, None, 0)); key.append(('T', v['name']))
    if which in ('all', 'pubs'):
        for v in allv:
            for pb in PUBS:
                for sd in PUB_SEEDS:
                    for seat in (0, 1): jobs.append(('pub', v, pb, sd, seat)); key.append(('P', v['name']))
    if which in ('all', 'mirror'):
        for v in allv[1:]:
            for sd in MIR_SEEDS:
                for seat in (0, 1): jobs.append(('mir', v, parent, sd, seat)); key.append(('M', v['name']))
    with mp.Pool(4) as pool: out = pool.map(_run, jobs, chunksize=1)
    R = {}
    for k, r in zip(key, out): R.setdefault(k, []).append(r)
    json.dump({'%s|%s' % k: v for k, v in R.items()}, open('/mnt/d/kaggle/kaggriculture/opening_lab/melon_run.json', 'w'))

    def tbl(pfx, title):
        if (pfx, 'parent') not in R: return
        par = R[(pfx, 'parent')]
        print('=== %s (n=%d, paired vs parent) ===' % (title, len(par)))
        print('%-16s %8s %9s %5s | %9s %7s %6s | %7s %7s %7s %7s %7s | %7s %6s %6s %6s' % (
            'variant', 'our$', 'd(me-op)', 'W', 'dd vs par', 'SE', 'pos', 'm@10.12', 'm@10.15', 'm@10.18', 'm@10.23', 'melonU', 'hold_h', 'DROP', 'PLACE', 'walk%'))
        for v in allv:
            if (pfx, v['name']) not in R: continue
            r = R[(pfx, v['name'])]
            d = [x['me'] - x['op'] for x in r]; dp = [x['me'] - x['op'] for x in par]
            dd = [i - j for i, j in zip(d, dp)]
            se = st.stdev(dd) / len(dd) ** 0.5 if v['name'] != 'parent' else 0.0
            ms = lambda h: st.mean(x['msold'].get(h, 0) for x in r)
            print('%-16s %8.0f %+9.0f %2d/%-2d| %+9.0f %7.0f %3d/%-2d | %7.1f %7.1f %7.1f %7.1f %7.0f | %7.0f %6.0f %6.0f %6.1f' % (
                v['name'], st.mean(x['me'] for x in r), st.mean(d), sum(1 for x in d if x > 0), len(d),
                st.mean(dd), se, sum(1 for x in dd if x > 0), len(dd),
                ms(12), ms(15), ms(18), ms(23), st.mean(x['sold']['MELON'] for x in r),
                st.mean(x['hold'] for x in r), st.mean(x['nd'] for x in r), st.mean(x['np'] for x in r), 100 * st.mean(x['wf'] for x in r)))
        print()

    tbl('T', 'RULER 1: 12 ladder tapes')
    tbl('P', 'RULER 2: v_pk58 / v48_agent / v_ik, seeds 1510000-1530000, both seats')
    if ('M', allv[-1]['name']) in R:
        print('=== RULER 3 (veto): mirror vs unmodified vN18c, 12 games ===')
        print('%-16s %6s %10s %8s %9s %9s' % ('variant', 'W/12', 'mean d$', 'SE', 'our$', 'parent$'))
        for v in allv[1:]:
            if ('M', v['name']) not in R: continue
            r = R[('M', v['name'])]; d = [x['me'] - x['op'] for x in r]
            print('%-16s %2d/%-3d %+10.0f %8.0f %9.0f %9.0f' % (
                v['name'], sum(1 for x in d if x > 0), len(d), st.mean(d), st.stdev(d) / len(d) ** 0.5,
                st.mean(x['me'] for x in r), st.mean(x['op'] for x in r)))


if __name__ == '__main__':
    main()
