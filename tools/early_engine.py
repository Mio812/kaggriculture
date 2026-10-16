# 早期资本流向仪: 同一尺子量 参照局(回放) vs 本地 agent 的逐日 市场订单(卖/买/雇) + 期末钱
# 用法: python early_engine.py vN8c.py 300001 [maxday=13]
import json, sys, importlib.util
from collections import Counter, defaultdict
from kaggle_environments import make

def day_market(get_action, get_farm, n_steps, maxday):
    rows = defaultdict(lambda: {'sell': Counter(), 'buy': Counter(), 'hire': 0, 'other': Counter()})
    money = {}
    for si in range(min(n_steps, (maxday + 1) * 24)):
        d = si // 24
        a = get_action(si)
        if isinstance(a, dict):
            for o in a.get('market') or []:
                if not o: continue
                k = o[0]
                if k == 'SELL': rows[d]['sell'][o[1]] += int(o[2])
                elif k in ('BUY_SEED', 'BUY_PRODUCT', 'BUY_ANIMAL'): rows[d]['buy'][o[1]] += int(o[2])
                elif k == 'HIRE': rows[d]['hire'] += 1
                else: rows[d]['other'][k] += 1
        if si % 24 == 23:
            money[d] = get_farm(si)['money']
    return rows, money

def fmt(rows, money, tag, maxday):
    print('== %s ==' % tag)
    for d in range(maxday + 1):
        r = rows[d]
        s = ' '.join('%s:%d' % (k[:4], v) for k, v in sorted(r['sell'].items()))
        b = ' '.join('%s:%d' % (k[:4], v) for k, v in sorted(r['buy'].items()))
        o = ' '.join('%s:%d' % (k, v) for k, v in sorted(r['other'].items()))
        print('d%-2d $%6.0f | hire %2d | SELL %-45s | BUY %-40s | %s' % (d, money.get(d, 0), r['hire'], s, b, o))

maxday = int(sys.argv[3]) if len(sys.argv) > 3 else 13
rep = json.load(open('/home/mio/kaggriculture/ep0830/102908815.json'))
ti = 1
rows_r, money_r = day_market(lambda si: rep['steps'][si][ti].get('action'),
                             lambda si: rep['steps'][si][0]['observation']['farms'][ti], len(rep['steps']), maxday)
fmt(rows_r, money_r, 'tetsuya 136k 参照 (seed of ep 102908815)', maxday)

path = sys.argv[1] if len(sys.argv) > 1 else 'vN8c.py'
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 300001
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, 'pass'])
rows_n, money_n = day_market(lambda si: env.steps[si][0].get('action'),
                             lambda si: env.steps[si][0]['observation']['farms'][0], len(env.steps), maxday)
fmt(rows_n, money_n, '%s seed%d (final %.0f)' % (path, seed, env.state[0]['reward'] or 0), maxday)
