# verify action/observation alignment + market/town schema
import json
f = '/mnt/d/kaggle/data/live_gold/105458810.json'
rep = json.load(open(f))
st = rep['steps']
print('steps[0][0].action =', json.dumps(st[0][0].get('action')))
print('steps[0][1].action =', json.dumps(st[0][1].get('action'))[:300])
print('steps[719][0].action =', json.dumps(st[719][0].get('action'))[:300])
for t in (30, 31, 32):
    ob = st[t][0]['observation']
    print(t, 'd%dh%d' % (ob['day'], ob['hour']), 'farmer', ob['farms'][0]['farmer'],
          'hands', ob['farms'][0]['hands'], 'act', json.dumps(st[t][0].get('action'))[:160])
print()
ob = st[100][0]['observation']
print('town keys:', list(ob['town'].keys()) if isinstance(ob['town'], dict) else ob['town'])
print('town:', json.dumps(ob['town'])[:600])
print()
print('market prices:', json.dumps(ob['market']['prices'])[:600])
print('market inventory:', json.dumps(ob['market']['inventory'])[:600])
print()
print('private shed:', json.dumps(ob['private']['shed'])[:300])
print('private seeds:', json.dumps(ob['private']['seeds'])[:300])
print('private inventories:', json.dumps(ob['private']['inventories'])[:400])
print()
print('obs.player:', ob.get('player'), ' st[100][1].obs.player:', st[100][1]['observation'].get('player'))
print('farm keys s1:', list(st[100][1]['observation']['farms'][1].keys()))
print('priv of p1:', json.dumps(st[100][1]['observation']['private'])[:300])
print()
print('configuration:', json.dumps(rep['configuration'])[:1500])
print()
print('rewards:', rep.get('rewards'), 'statuses:', rep.get('statuses'))
# tile sample
for row in ob['farms'][0]['tiles']:
    for c in row:
        if isinstance(c, dict):
            print('tile sample:', json.dumps(c)); break
    else:
        continue
    break
