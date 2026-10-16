import sys, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
g = kagsim.Game(1500000)
o = g.observe(0)
print('top keys:', sorted(o.keys()))
me = o['farms'][0]
print('farm keys:', sorted(me.keys()))
print('farmer:', me['farmer'], 'hands:', me['hands'])
print('unlocked_quadrants:', me.get('unlocked_quadrants'))
print('private keys:', sorted(me.get('private', {}).keys()) if 'private' in me else 'NO private')
t = me['tiles']
print('tiles type', type(t), 'len', len(t), 'row0 len', len(t[0]))
print('row0:', t[0][:3])
print('row5:', t[5][:3])
for k in o:
    if k != 'farms':
        print('OBS[%s] =' % k, json.dumps(o[k])[:400])
