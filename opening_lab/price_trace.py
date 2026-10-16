# Why-diagnostic: market price + our shed + our production for parent vs one variant, averaged over the 12 tapes.
import os, sys, json, glob, statistics as st, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
DEV = '/home/mio/kaggriculture/dev'
AGENT = os.path.join(DEV, 'vN18c.py')
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
ITEMS = ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'FERTILIZER', 'MELON', 'WHEAT', 'TOMATO')
DAYS = tuple(range(0, 29, 2))


def _run(job):
    spec, tp = job
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(AGENT, 'c'); a._P.update(spec.get('P') or {})
    ht = spec.get('HERD_TOT')
    if ht: a._HERD_TOT.clear(); a._HERD_TOT.update({int(k): int(v) for k, v in ht.items()})
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tp))['seed'])
    px, inv = {}, {}
    for t in range(719):
        d, h = t // 24, t % 24
        if h == 0:
            row = (spec.get('PD') or {}).get(str(d))
            if row: a._P.update(row)
        if h == 12 and d in DAYS:
            o = g.observe(0); mk = o['market']
            px[d] = {k: float((mk.get('prices') or {}).get(k, 0)) for k in ITEMS}
            inv[d] = {k: float((mk.get('inventory') or {}).get(k, 0)) for k in ITEMS}
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    tl = g.telemetry(0)
    return {'px': px, 'inv': inv, 'prod': tl['produced_by_item'], 'sold': tl['sold_by_item'],
            'rev': tl['sell_revenue'], 'spend': tl['total_spend'], 'hire': tl.get('hire_paid', 0),
            'me': g.observe(0)['farms'][0]['money']}


if __name__ == '__main__':
    specs = json.load(open(sys.argv[1]))
    names = sys.argv[2].split(',') if len(sys.argv) > 2 else [s['name'] for s in specs]
    allv = [{'name': 'parent', 'P': {}}] + [s for s in specs if s['name'] in names]
    jobs, key = [], []
    for v in allv:
        for tp in TAPES: jobs.append((v, tp)); key.append(v['name'])
    with mp.Pool(4) as pool: out = pool.map(_run, jobs, chunksize=1)
    R = {}
    for k, r in zip(key, out): R.setdefault(k, []).append(r)
    for it in ITEMS:
        print('--- %s market price (mean over 12 tapes, noon) ---' % it)
        for v in allv:
            r = R[v['name']]
            print('%-14s ' % v['name'] + ' '.join('d%-2d %5.0f' % (d, st.mean(x['px'][d][it] for x in r)) for d in DAYS))
    print()
    print('%-14s %9s %9s %9s %9s | %s' % ('variant', 'money', 'revenue', 'spend', 'hire', 'produced (mean)'))
    for v in allv:
        r = R[v['name']]
        pr = {}
        for x in r:
            for k, q in x['prod'].items(): pr[k] = pr.get(k, 0) + q / len(r)
        print('%-14s %9.0f %9.0f %9.0f %9.0f | %s' % (
            v['name'], st.mean(x['me'] for x in r), st.mean(x['rev'] for x in r), st.mean(x['spend'] for x in r),
            st.mean(x['hire'] for x in r), {k: round(q) for k, q in sorted(pr.items()) if round(q)}))
    print()
    print('%-14s %s' % ('variant', 'sold (mean)'))
    for v in allv:
        r = R[v['name']]
        sd = {}
        for x in r:
            for k, q in x['sold'].items(): sd[k] = sd.get(k, 0) + q / len(r)
        print('%-14s %s' % (v['name'], {k: round(q) for k, q in sorted(sd.items()) if round(q)}))
