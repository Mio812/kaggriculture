# 底座对标仪: 同一把尺子量 vN1(本地跑) vs tetsuya参照局(回放) 的逐日op构成与产出
import json, sys, importlib.util
from collections import Counter, defaultdict
from kaggle_environments import make

OPS = ('WATER', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'HARVEST', 'FERTILIZE', 'PLANT', 'DIG', 'PICKUP', 'DROP')
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}

def day_table_from_stream(get_action, get_farm, n_steps):
    days = defaultdict(Counter)
    state = {}
    for si in range(n_steps):
        d = si // 24
        a = get_action(si)
        if isinstance(a, dict):
            ops = [a.get('farmer')] + list(a.get('hands') or [])
            days[d]['units'] = max(days[d]['units'], len(ops))
            for op in ops:
                o = op[0] if op else 'PASS'
                if o in MOVES: days[d]['MOVE'] += 1
                elif o == 'PASS': days[d]['PASS'] += 1
                else: days[d][o] += 1
        if si % 24 == 23:
            f = get_farm(si)
            money = f['money']
            straw = anim = 0
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict):
                        if t.get('crop') == 'STRAWBERRY': straw += 1
                        elif t.get('animal'): anim += 1
            state[d] = (money, straw, anim)
    return days, state

def fmt(days, state, tag):
    print('== %s ==' % tag)
    print('%3s %3s %5s %4s %4s %4s %4s %4s %4s %4s %5s %5s | %7s %3s %3s' % (
        'day', 'U', 'WATER', 'FEED', 'CARE', 'FERT', 'HARV', 'FRTZ', 'PLNT', 'PICK', 'MOVE', 'PASS', '钱', '莓', '畜'))
    for d in list(range(0, 14)) + [15, 18, 21, 24, 27]:
        r = days.get(d, Counter()); s = state.get(d, (0, 0, 0))
        print('%3d %3d %5d %4d %4d %4d %4d %4d %4d %4d %5d %5d | %7.0f %3d %3d' % (
            d, r['units'], r['WATER'], r['FEED'], r['CARE'], r['COLLECT_FERTILIZER'], r['HARVEST'],
            r['FERTILIZE'], r['PLANT'], r['PICKUP'], r['MOVE'], r['PASS'], s[0], s[1], s[2]))

# --- tetsuya 参照 ---
rep = json.load(open('/home/mio/kaggriculture/ep0830/102908815.json'))
ti = 1
days_r, state_r = day_table_from_stream(
    lambda si: rep['steps'][si][ti].get('action'),
    lambda si: rep['steps'][si][0]['observation']['farms'][ti],
    len(rep['steps']))
# --- vN1 本地 ---
path = sys.argv[1] if len(sys.argv) > 1 else 'vN1.py'
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 300001
spec = importlib.util.spec_from_file_location('m', path)
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
def get_a(si):
    try: return mod.agent(env.steps[si][0]['observation'])
    except Exception: return None
days_n, state_n = day_table_from_stream(
    get_a, lambda si: env.steps[si][0]['observation']['farms'][0], len(env.steps))

fmt(days_r, state_r, 'tetsuya 136k 参照')
fmt(days_n, state_n, '%s seed%d (final %.0f)' % (path, seed, env.state[0]['reward'] or 0))
