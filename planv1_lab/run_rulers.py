# -*- coding: utf-8 -*-
"""Four rulers for plan v1, all paired against vN22a on the same town+seat.

  A  ourband : 4 same-band ladder tapes  x 2 seats
  B  newpool : 11 non-r5 tapes in ladder_opp_tapes_new (name contains 765581 = excluded), seat 0
  C  v48     : v48_agent.py, seeds 1510000..1560000 x 2 seats
  D  mirror  : vN40a vs vN22a head to head, 24 towns x 2 seats   (veto only)

Reports per ruler: mean delta money-difference +/- SE, paired-positive count, and BOTH
our money and the opponent's money (different statistics, they often move together).
Also dumps vN40a's per-day plan-vs-achieved ledger (_PLANDEV) for tracking fidelity.

usage: run_rulers.py --plan plans/plan_v1.json [--rulers ABCD] [--procs 6]
"""
import argparse, glob, json, os, statistics as st, sys, time
from multiprocessing import Pool

DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
V48_SEEDS = [1510000 + 10000 * k for k in range(6)]          # 1510000..1560000
MIRROR_SEEDS = [1510000 + 10000 * k for k in range(24)]      # 24 towns
KNOBS = {'plan_over_k': 1.0}          # measured better than the default 0 suppression


def _init():
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')


def play(job):
    """job = (agent, plan, opponent_kind, opponent_ref, seat, want_dev, knobs)"""
    agent, plan, okind, oref, seat, want_dev = job[:6]
    knobs = job[6] if len(job) > 6 else None
    _init()
    import kagsim, grand_arena as GA
    if okind == 'tape':
        os.environ['TAPE_FILE'] = oref
        seed = int(json.load(open(oref))['seed'])
        opp_file = 'tape_agent.py'
    else:
        os.environ.pop('TAPE_FILE', None)
        seed = int(oref)
        opp_file = okind
    os.environ['PLAN_FILE'] = plan or ''
    a = GA.load_agent(os.path.join(DEV, agent), 'c')
    try:
        a._P['plan_file'] = plan or ''
        if plan:
            a._P.update(KNOBS)
            a._P.update(knobs or {})
    except Exception:
        pass
    b = GA.load_agent(os.path.join(DEV, opp_file), 'o')
    g = kagsim.Game(seed)
    t0 = time.time()
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(a.agent(o0), b.agent(o1))
        else:
            g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']
    me, op = (f[seat]['money'], f[1 - seat]['money'])
    dev = list(getattr(a, '_PLANDEV', {}).get('rows', [])) if want_dev else []
    return dict(agent=agent, opp=str(oref), seat=seat, me=me, op=op, diff=me - op,
                dev=dev, secs=time.time() - t0)


def ruler(name, pairs, plan, procs, want_dev=False, knobs=None):
    """pairs = [(okind, oref, seat), ...]"""
    jobs = []
    for okind, oref, seat in pairs:
        jobs.append(('vN22a.py', None, okind, oref, seat, False, None))
        jobs.append(('vN40a.py', plan, okind, oref, seat, want_dev, knobs))
    with Pool(procs) as p:
        res = p.map(play, jobs)
    par = res[0::2]
    cnd = res[1::2]
    d = [c['diff'] - q['diff'] for c, q in zip(cnd, par)]
    dme = [c['me'] - q['me'] for c, q in zip(cnd, par)]
    dop = [c['op'] - q['op'] for c, q in zip(cnd, par)]
    se = (st.stdev(d) / len(d) ** 0.5) if len(d) > 1 else 0.0
    out = dict(
        name=name, n=len(d),
        par_me=st.mean(x['me'] for x in par), par_op=st.mean(x['op'] for x in par),
        par_diff=st.mean(x['diff'] for x in par),
        cnd_me=st.mean(x['me'] for x in cnd), cnd_op=st.mean(x['op'] for x in cnd),
        cnd_diff=st.mean(x['diff'] for x in cnd),
        delta=st.mean(d), se=se, pos=sum(1 for x in d if x > 0),
        d_me=st.mean(dme), d_op=st.mean(dop),
        par_win=sum(1 for x in par if x['diff'] > 0),
        cnd_win=sum(1 for x in cnd if x['diff'] > 0),
        rows=[dict(opp=os.path.basename(c['opp'])[:14], seat=c['seat'],
                   par_me=q['me'], par_op=q['op'], cnd_me=c['me'], cnd_op=c['op'],
                   d=c['diff'] - q['diff']) for c, q in zip(cnd, par)],
        dev=[c['dev'] for c in cnd if c['dev']])
    return out


def show(o):
    print('\n== %s  (n=%d paired games) ==' % (o['name'], o['n']))
    print('  %-26s %10s %10s %10s   wins' % ('', 'our money', 'opp money', 'money diff'))
    print('  %-26s %10.0f %10.0f %+10.0f   %d/%d'
          % ('vN22a (parent)', o['par_me'], o['par_op'], o['par_diff'],
             o['par_win'], o['n']))
    print('  %-26s %10.0f %10.0f %+10.0f   %d/%d'
          % ('vN40a + plan v1', o['cnd_me'], o['cnd_op'], o['cnd_diff'],
             o['cnd_win'], o['n']))
    print('  paired  d(money diff) %+8.0f +/- %6.0f   d(our money) %+8.0f'
          '   d(opp money) %+8.0f   positive %d/%d'
          % (o['delta'], o['se'], o['d_me'], o['d_op'], o['pos'], o['n']))
    for r in o['rows']:
        print('    %-16s seat%d  parent %8.0f|%8.0f   cand %8.0f|%8.0f   d %+9.0f'
              % (r['opp'], r['seat'], r['par_me'], r['par_op'],
                 r['cnd_me'], r['cnd_op'], r['d']))


CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
SPECIES = ('COW', 'SHEEP', 'GOOSE')


def fidelity(devs, plan):
    """|plan - achieved| per day, averaged over games."""
    print('\n== per-day tracking fidelity (SIGNED plan - achieved; + = executor under-delivers;'
          ' mean over %d games) ==' % len(devs))
    print('  %-11s %s' % ('day', ' '.join('%4d' % d for d in range(30))))
    tot = {}

    def line(label, get, signed=True):
        vals, absv = [], []
        for d in range(30):
            xs = []
            for rows in devs:
                for r in rows:
                    if r['day'] == d:
                        v = get(r)
                        if v is not None:
                            xs.append(v)
            vals.append(st.mean(xs) if xs else None)
            absv.append(st.mean(abs(x) for x in xs) if xs else None)
        print('  %-11s %s' % (label, ' '.join('%+4.0f' % v if v is not None else '   .'
                                              for v in vals)))
        got = [v for v in absv if v is not None]
        if got:
            tot[label] = st.mean(got)

    for c in CROPS:
        line('plant ' + c[:5], lambda r, c=c: None if 'plant_plan' not in r else
             r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0))
    for c in CROPS:
        line('+seed ' + c[:5], lambda r, c=c: None if 'plant_plan' not in r else
             r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0) - r['seeds'].get(c, 0))
    for s in SPECIES:
        line('herd ' + s[:5], lambda r, s=s: None if 'herd_plan' not in r else
             r['herd_plan'].get(s, 0) - r['herd_got'].get(s, 0))
    line('hands', lambda r: None if r.get('hands_plan') is None else
         r['hands_plan'] - r['hands_got'])
    print('\n  season mean |plan-achieved|:  '
          + '   '.join('%s %.2f' % (k, v) for k, v in tot.items()))
    # signed bias: is the executor systematically under- or over-shooting?
    print('\n  signed mean (plan - achieved); + = executor UNDER-delivers:')
    for lbl, get in ([('plant ' + c[:5], (lambda r, c=c: None if 'plant_plan' not in r
                                          else r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0)))
                      for c in CROPS]
                     + [('herd ' + s[:5], (lambda r, s=s: None if 'herd_plan' not in r
                                           else r['herd_plan'].get(s, 0) - r['herd_got'].get(s, 0)))
                        for s in SPECIES]
                     + [('hands', lambda r: None if r.get('hands_plan') is None
                         else r['hands_plan'] - r['hands_got'])]):
        xs = [get(r) for rows in devs for r in rows if get(r) is not None]
        if xs:
            print('    %-12s %+6.2f   (worst day %+d)' % (lbl, st.mean(xs),
                                                          max(xs, key=abs)))
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', default='/mnt/d/kaggle/kaggriculture/planv1_lab/plans/plan_v1.json')
    ap.add_argument('--rulers', default='ABCD')
    ap.add_argument('--procs', type=int, default=6)
    ap.add_argument('--knobs', default='', help='extra _P overrides for the candidate')
    ap.add_argument('--out', default='/mnt/d/kaggle/kaggriculture/planv1_lab/ruler_out.json')
    A = ap.parse_args()
    KN = json.loads(A.knobs) if A.knobs else None
    if KN:
        print('candidate extra knobs: %s' % KN)

    ourband = sorted(glob.glob(os.path.join(OURBAND, '*.json')))
    newpool = [f for f in sorted(glob.glob(os.path.join(NEWPOOL, '*.json')))
               if '765581' not in os.path.basename(f)]
    assert len(ourband) == 4, ourband
    assert len(newpool) == 11, len(newpool)

    all_out, devs = {}, []
    t0 = time.time()
    if 'A' in A.rulers:
        o = ruler('A  ourband (4 same-band tapes x 2 seats)',
                  [('tape', f, s) for f in ourband for s in (0, 1)],
                  A.plan, A.procs, want_dev=True, knobs=KN)
        show(o); all_out['A'] = o; devs += o['dev']
    if 'B' in A.rulers:
        o = ruler('B  newpool (11 non-r5 tapes, seat 0)',
                  [('tape', f, 0) for f in newpool], A.plan, A.procs, want_dev=True, knobs=KN)
        show(o); all_out['B'] = o; devs += o['dev']
    if 'C' in A.rulers:
        o = ruler('C  v48_agent (6 towns 1510000-1560000 x 2 seats)',
                  [('v48_agent.py', s, seat) for s in V48_SEEDS for seat in (0, 1)],
                  A.plan, A.procs, knobs=KN)
        show(o); all_out['C'] = o
    if 'D' in A.rulers:
        o = ruler('D  mirror vs vN22a (24 towns x 2 seats) -- VETO ONLY',
                  [('vN22a.py', s, seat) for s in MIRROR_SEEDS for seat in (0, 1)],
                  A.plan, A.procs, knobs=KN)
        show(o); all_out['D'] = o
    if devs:
        all_out['fidelity'] = fidelity(devs, A.plan)
    print('\ntotal %.0fs' % (time.time() - t0))
    json.dump(all_out, open(A.out, 'w'), indent=1, default=float)
    print('wrote %s' % A.out)


if __name__ == '__main__':
    main()
