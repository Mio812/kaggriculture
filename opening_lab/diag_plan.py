import os, sys, json, glob
os.environ.setdefault('DISPATCH_DEBUG', 'plan')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPE = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105472346_58cdd9.json'
os.environ['TAPE_FILE'] = TAPE
a = GA.load_agent(os.path.join(DEV, 'vN18c.py'), 'c')
b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
seed = json.load(open(TAPE))['seed']
g = kagsim.Game(seed)


def counts(f):
    c = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0, 'PLANT': 0, 'PASTURE': 0, 'COOP': 0}
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('animal') in c: c[t['animal']] += 1
                elif t.get('kind') == 'PLANT': c['PLANT'] += 1
                elif t.get('kind') in ('PASTURE', 'COOP'): c[t['kind']] += 1
    return c


for t in range(719):
    if t % 24 == 12:
        o = g.observe(0); fs = o['farms']
        m, p = counts(fs[0]), counts(fs[1])
        pr = o['private']
        print('[D] d%-2d us %d/%d/%d pl%-3d h%-2d $%-8.0f seed=%s shed=%s | them %d/%d/%d pl%-3d h%-2d $%-8.0f' % (
            o['day'], m['COW'], m['SHEEP'], m['GOOSE'], m['PLANT'], len(fs[0]['hands']), fs[0]['money'],
            {k: v for k, v in (pr.get('seeds') or {}).items() if v},
            {k: v for k, v in (pr.get('shed') or {}).items() if v},
            p['COW'], p['SHEEP'], p['GOOSE'], p['PLANT'], len(fs[1]['hands']), fs[1]['money']), file=sys.stderr)
    g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
f = g.observe(0)['farms']
tl = g.telemetry(0); to = g.telemetry(1)
print('FINAL us=%.0f them=%.0f' % (f[0]['money'], f[1]['money']))
print('us  sold', tl['sold_by_item'], 'units', tl['sold_units'], 'spend', tl['total_spend'])
print('us  refused', {k: v for k, v in tl.items() if k.startswith('refused')}, 'discard', tl.get('discarded_by_item'), tl.get('shed_discarded_units'))
print('us  produced', tl['produced_by_item'])
print('opp sold', to['sold_by_item'], 'units', to['sold_units'], 'spend', to['total_spend'])
print('opp produced', to['produced_by_item'])
