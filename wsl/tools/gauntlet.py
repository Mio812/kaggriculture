# 真实对手角斗场: 候选 vs 24条分段真人磁带, 按段出 W/L 与钱差(天梯期望的诚实读数)
# 用法: python gauntlet.py 候选.py [seed=880000]
import csv, sys, os
from kaggle_environments import make

DEV = '/home/mio/kaggriculture/dev'
cand = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 880000
opps = list(csv.DictReader(open('/mnt/d/kaggle/data/opp_pool/opp_manifest.csv')))
stats = {}
for o in opps:
    op_path = os.path.join(DEV, o['name'] + '.py')
    if not os.path.exists(op_path): continue
    env = make('kaggriculture', configuration={'seed': seed})
    env.run([os.path.join(DEV, cand), op_path])
    a, b = env.state[0]['reward'] or 0, env.state[1]['reward'] or 0
    bn = o['band']
    st = stats.setdefault(bn, [0, 0, 0.0, 0.0])
    if a > b: st[0] += 1
    elif a < b: st[1] += 1
    st[2] += a; st[3] += b
    print('%s vs %s(r%s): %.0f - %.0f %s' % (cand, o['name'], o['rating'], a, b, 'W' if a > b else 'L'), flush=True)
print('==== %s 分段战绩 ====' % cand)
for bn in ('B1', 'B2', 'B3', 'B4'):
    if bn not in stats: continue
    w, l, ma, mb = stats[bn]
    n = w + l
    print('%s: %dW-%dL  我方均$%.0f 对方均$%.0f' % (bn, w, l, ma / max(1, n), mb / max(1, n)))
