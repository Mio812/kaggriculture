# 施肥链逐小时追踪: 仓肥 / 各单位背包肥 / 待施莓数(8<=age<=15 且未在肥期) / 施肥与领肥动作
# 用法: python fert_trace.py vN9d.py 300001 day
import sys
from collections import Counter
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2]); day = int(sys.argv[3])
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
print('== %s seed%d day%d final %.0f ==' % (path, seed, day, env.state[0]['reward'] or 0))
for h in range(24):
    si = day * 24 + h
    if si + 1 >= len(env.steps): break
    ob = env.steps[si][0]['observation']; me = ob['farms'][0]; priv = ob['private']
    a = env.steps[si + 1][0].get('action') or {}   # 该 obs 下做出的动作在下一条记录里
    due = infert = 0
    for row in me['tiles']:
        for t in row:
            if isinstance(t, dict) and t.get('crop') == 'STRAWBERRY':
                age = ob['day'] - t.get('planted_day', ob['day'])
                fu = t.get('fertilized_until_day', -1)
                if 8 <= age <= 15:
                    if fu < ob['day']: due += 1
                    else: infert += 1
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    oc = Counter()
    for o in ops:
        if not o: continue
        if o[0] == 'PICKUP' and len(o) > 1 and o[1] == 'FERTILIZER': oc['PICK_FERT'] += 1
        elif o[0] in ('FERTILIZE', 'DROP', 'COLLECT_FERTILIZER'): oc[o[0]] += 1
    invf = [iv.get('FERTILIZER', 0) for iv in (priv.get('inventories') or [])]
    mk = [o for o in (a.get('market') or []) if o and o[1:2] == ['FERTILIZER']]
    print('h%02d shedF=%2d invF=%s due=%2d infert=%2d | %s | %s' % (h, (priv.get('shed') or {}).get('FERTILIZER', 0), invf, due, infert, dict(oc), mk))
