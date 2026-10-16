import os, sys, json, glob, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
tp = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[0]
os.environ['TAPE_FILE'] = tp
KN = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {'hold_sell': 'STRAWBERRY:17,TOMATO:21,EGG:21'}
AG = sys.argv[2] if len(sys.argv) > 2 else 'vN26a.py'
a = GA.load_agent(os.path.join(DEV, AG), 'c'); a._P.update(KN)
b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
g = kagsim.Game(json.load(open(tp))['seed'])
sold_h = collections.defaultdict(collections.Counter); place_h = collections.defaultdict(collections.Counter)
mkt_hold = collections.Counter(); prev = dict(g.telemetry(0)['sold_by_item'])
carry23 = collections.Counter()
for i in range(719):
    ob = g.observe(0); h = ob['hour']; d = ob['day']
    A = a.agent(ob)
    for o in [A['farmer']] + list(A['hands']):
        if o and o[0] == 'PLACE' and len(o) >= 3: place_h[o[1]][h] += int(o[2])
    for o in A['market'][:10]:
        if o and o[0] == 'SELL' and o[1] in ('STRAWBERRY', 'TOMATO', 'EGG'): mkt_hold[(o[1], h)] += o[2]
    if h == 23:
        for iv in ob['private']['inventories']:
            for k, v in iv.items(): carry23[k] += v
    g.step(A, b.agent(g.observe(1)))
    cur = g.telemetry(0)['sold_by_item']
    for k, v in cur.items():
        dv = v - prev.get(k, 0)
        if dv: sold_h[k][h] += dv
    prev = dict(cur)
tel = g.telemetry(0)
print('tape=%s knobs=%s' % (os.path.basename(tp), KN))
print('money me=%.0f opp=%.0f' % (g.observe(0)['farms'][0]['money'], g.observe(0)['farms'][1]['money']))
print('sold=%s' % {k: v for k, v in tel['sold_by_item'].items() if v})
print('shed_discarded=%d discarded=%s sell_dead=%d' % (tel['shed_discarded_units'], {k: v for k, v in tel['discarded_by_item'].items() if v}, tel['sell_dead_units']))
print('carried at h23 (summed over days): %s' % dict(carry23))
for it in ('STRAWBERRY', 'TOMATO', 'EGG', 'MILK', 'MELON'):
    print('  SOLD  %-11s ' % it + ' '.join('h%d:%d' % (h, sold_h[it][h]) for h in range(24) if sold_h[it][h]))
for it in sorted(place_h):
    print('  PLACE %-11s ' % it + ' '.join('h%d:%d' % (h, place_h[it][h]) for h in range(24) if place_h[it][h]))
