# Diagnostic: shed occupancy by hour, carried inventory composition, DROP frequency, for vN22a vs a tape.
import os, sys, json, glob, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
HELD = ('STRAWBERRY', 'TOMATO', 'EGG')

shed_by_hour = collections.defaultdict(list)
carry_by_hour = collections.defaultdict(lambda: collections.defaultdict(float))
held_carry_hour = collections.defaultdict(lambda: collections.defaultdict(float))
drops = collections.Counter()
drop_with_held = collections.Counter()
sold_hour = collections.defaultdict(lambda: collections.Counter())
n = 0
for tp in TAPES[:4]:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'c')
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    seed = json.load(open(tp))['seed']
    g = kagsim.Game(seed)
    prev_sold = dict(g.telemetry(0)['sold_by_item'])
    n += 1
    for _ in range(719):
        ob = g.observe(0)
        d, h = ob['day'], ob['hour']
        priv = ob['private']
        shed = priv['shed'] or {}
        st = sum(shed.values())
        shed_by_hour[h].append(st)
        A = a.agent(ob)
        acts = [A['farmer']] + list(A['hands'])
        for ui, iv in enumerate(priv['inventories'] or []):
            for k, v in iv.items():
                carry_by_hour[h][k] += v
        for ui, act in enumerate(acts):
            if act and act[0] == 'DROP':
                drops[h] += 1
                iv = (priv['inventories'] or [{}])[ui] if ui < len(priv['inventories']) else {}
                if any(iv.get(x, 0) > 0 for x in HELD):
                    drop_with_held[h] += 1
        g.step(A, b.agent(g.observe(1)))
        t = g.telemetry(0)['sold_by_item']
        for k, v in t.items():
            dv = v - prev_sold.get(k, 0)
            if dv: sold_hour[k][h] += dv
        prev_sold = dict(t)
    tel = g.telemetry(0)
    print('%s money=%.0f shed_discarded=%d discarded=%s' % (os.path.basename(tp), g.observe(0)['farms'][0]['money'], tel['shed_discarded_units'], {k: v for k, v in tel['discarded_by_item'].items() if v}))

print('\n-- shed total by hour (mean / p90 / max over %d games) --' % n)
for h in range(24):
    v = sorted(shed_by_hour[h])
    print('  h%-2d mean=%6.1f p90=%5.0f max=%5.0f  frac>=95: %.2f' % (h, sum(v) / len(v), v[int(0.9 * len(v))], v[-1], sum(1 for x in v if x >= 95) / len(v)))

print('\n-- carried units by hour (per game) --')
items = ['STRAWBERRY', 'TOMATO', 'EGG', 'MILK', 'WOOL', 'MELON', 'WHEAT', 'FERTILIZER']
print('     ' + ' '.join('%10s' % i for i in items))
for h in range(24):
    print('  h%-2d ' % h + ' '.join('%10.2f' % (carry_by_hour[h][i] / n) for i in items))

print('\n-- DROP actions by hour (per game): total / with held item on board --')
for h in range(24):
    print('  h%-2d %6.2f  %6.2f' % (h, drops[h] / n, drop_with_held[h] / n))

print('\n-- sold units by hour (per game) --')
print('     ' + ' '.join('%10s' % i for i in items))
for h in range(24):
    print('  h%-2d ' % h + ' '.join('%10.2f' % (sold_hour[i][h] / n) for i in items))
