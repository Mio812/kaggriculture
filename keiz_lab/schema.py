# schema probe on one keiz replay
import json, sys
f = '/mnt/d/kaggle/data/live_gold/105458810.json'
rep = json.load(open(f))
print('top keys:', list(rep.keys()))
info = rep.get('info', {})
print('info keys:', list(info.keys()))
print('TeamNames:', info.get('TeamNames'))
print('n steps:', len(rep['steps']))
s0 = rep['steps'][0]
print('step0 len:', len(s0), 'entry keys:', list(s0[0].keys()))
print('step0[0] status:', s0[0].get('status'), 'reward', s0[0].get('reward'))
ob = s0[0]['observation']
print('obs keys:', list(ob.keys()))
print('obs step/day/hour:', {k: ob.get(k) for k in ('step','day','hour','remainingOverageTime')})
print('farms len:', len(ob['farms']))
print('farm0 keys:', list(ob['farms'][0].keys()))
print('private keys:', list((ob.get('private') or {}).keys()))
print('market keys:', list((ob.get('market') or {}).keys()) if isinstance(ob.get('market'), dict) else type(ob.get('market')))
print()
print('--- step 1 action ---')
s1 = rep['steps'][1]
print('s1[0] keys:', list(s1[0].keys()))
print('s1[0] action:', json.dumps(s1[0].get('action'))[:800])
print('s1[1] action:', json.dumps(s1[1].get('action'))[:400])
print()
print('--- step 30 ---')
s = rep['steps'][30]
print('act0:', json.dumps(s[0].get('action'))[:900])
ob0 = s[0]['observation']
print('day/hour:', ob0.get('day'), ob0.get('hour'), 'step', ob0.get('step'))
print('farm0 money', ob0['farms'][0].get('money'), 'hands', ob0['farms'][0].get('hands'))
print('obs[1] present?', 'observation' in s[1], list(s[1]['observation'].keys()) if 'observation' in s[1] else None)
