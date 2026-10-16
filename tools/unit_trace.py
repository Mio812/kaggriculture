# 单位级逐小时追踪: 某一天每小时每个单位的 (x,y)+动作, 用于看「来回走不到」类调度病
# 用法: python unit_trace.py vN9a.py 300001 day [h_from h_to]
import sys
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2]); day = int(sys.argv[3])
h0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
h1 = int(sys.argv[5]) if len(sys.argv) > 5 else 23
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
print('== %s seed%d day%d final %.0f ==' % (path, seed, day, env.state[0]['reward'] or 0))
AB = {'NORTH': '^', 'SOUTH': 'v', 'EAST': '>', 'WEST': '<', 'PASS': '.', 'WATER': 'W', 'PLANT': 'P', 'FEED': 'F',
      'CARE': 'C', 'COLLECT_FERTILIZER': 'Z', 'HARVEST': 'H', 'PICKUP': 'K', 'PLACE': 'L', 'BUILD_PASTURE': 'B',
      'BUILD_COOP': 'b', 'DIG': 'D', 'FERTILIZE': 'T', 'DROP': 'R'}
for h in range(h0, h1 + 1):
    si = day * 24 + h
    if si >= len(env.steps): break
    st = env.steps[si][0]; ob = st['observation']; me = ob['farms'][0]; priv = ob['private']
    a = st.get('action') or {}
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    units = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
    cells = []
    for i, u in enumerate(units):
        o = ops[i] if i < len(ops) and ops[i] else ['PASS']
        tag = AB.get(o[0], o[0][:2])
        if o[0] in ('PLANT', 'PICKUP', 'DROP', 'PLACE') and len(o) > 1: tag += str(o[1])[:2].lower()
        cells.append('%d,%d%s' % (u[0], u[1], tag))
    seeds = priv.get('seeds') or {}
    print('h%02d $%5.0f seeds S%d M%d W%d | %s' % (h, me['money'], seeds.get('STRAWBERRY', 0), seeds.get('MELON', 0), seeds.get('WHEAT', 0), ' '.join(cells)))
