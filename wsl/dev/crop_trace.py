# 作物普查: 逐日 h23 各作物数 / 未浇数 / 草 / 空格 / 棚, 定位作物消失机制
# 用法: python crop_trace.py vN9a.py 300001 [d_to=16]
import sys
from collections import Counter
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2])
d1 = int(sys.argv[3]) if len(sys.argv) > 3 else 16
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
print('== %s seed%d final %.0f ==' % (path, seed, env.state[0]['reward'] or 0))
print('day  straw(unw) melon(unw) wheat(unw) weed free past coop | seeds | acts(PLANT/WATER/DIG/HARV)')
for d in range(d1 + 1):
    si = d * 24 + 23
    if si >= len(env.steps): break
    ob = env.steps[si][0]['observation']; me = ob['farms'][0]; priv = ob['private']
    c = Counter(); unw = Counter()
    for row in me['tiles']:
        for t in row:
            if t is None: c['free'] += 1
            elif isinstance(t, dict):
                k = t.get('kind')
                if k == 'PLANT':
                    c[t['crop']] += 1
                    if not t.get('watered_today'): unw[t['crop']] += 1
                elif k == 'WEED': c['weed'] += 1
                elif k == 'PASTURE': c['past'] += 1
                elif k == 'COOP': c['coop'] += 1
    acts = Counter()
    for h in range(24):
        a = env.steps[d * 24 + h][0].get('action') or {}
        for o in [a.get('farmer')] + list(a.get('hands') or []):
            if o and o[0] in ('PLANT', 'WATER', 'DIG', 'HARVEST'): acts[o[0]] += 1
    print('%3d  %3d(%2d)    %3d(%2d)    %3d(%2d)   %3d  %3d  %3d  %3d | %s | P%d W%d D%d H%d' % (
        d, c['STRAWBERRY'], unw['STRAWBERRY'], c['MELON'], unw['MELON'], c['WHEAT'], unw['WHEAT'],
        c['weed'], c['free'], c['past'], c['coop'], dict(priv.get('seeds') or {}),
        acts['PLANT'], acts['WATER'], acts['DIG'], acts['HARVEST']))
