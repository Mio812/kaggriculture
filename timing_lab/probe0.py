import sys, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim
g = kagsim.Game(1510000)
print('Game methods:', [m for m in dir(g) if not m.startswith('_')])
print('module:', [m for m in dir(kagsim) if not m.startswith('_')])
t = g.telemetry(0)
print('telemetry keys:', sorted(t.keys()))
for k in sorted(t.keys()):
    v = t[k]
    s = repr(v)
    print('  %-24s %s' % (k, s[:200]))
ob = g.observe(0)
print('obs keys:', sorted(ob.keys()))
print('private keys:', sorted(ob['private'].keys()))
print('town:', ob.get('town'))
