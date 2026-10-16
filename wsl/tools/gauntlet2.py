# 真实顶级对手循环模拟: 候选 vs B3/B4 真人带, 双席 x 多种子(提交裁决级读数)
# 用法: python gauntlet2.py 候选.py
import csv, sys, os
from kaggle_environments import make

DEV = '/home/mio/kaggriculture/dev'
cand = sys.argv[1]
SEEDS = [1200000, 1210000]
opps = [o for o in csv.DictReader(open('/mnt/d/kaggle/data/opp_pool/opp_manifest.csv')) if o['band'] in ('B3', 'B4')]
stats = {}
for o in opps:
    op_path = os.path.join(DEV, o['name'] + '.py')
    if not os.path.exists(op_path): continue
    for seed in SEEDS:
        for order in (0, 1):
            pair = [os.path.join(DEV, cand), op_path] if order == 0 else [op_path, os.path.join(DEV, cand)]
            env = make('kaggriculture', configuration={'seed': seed})
            env.run(pair)
            r = [st['reward'] or 0 for st in env.state]
            a, b = (r[0], r[1]) if order == 0 else (r[1], r[0])
            bn = o['band']
            st_ = stats.setdefault(bn, [0, 0, 0.0, 0.0])
            if a > b: st_[0] += 1
            elif a < b: st_[1] += 1
            st_[2] += a; st_[3] += b
print('==== %s 顶级循环模拟(B3/B4 x 双席 x %d种子) ====' % (cand, len(SEEDS)))
tw = tl = 0
for bn in ('B3', 'B4'):
    if bn not in stats: continue
    w, l, ma, mb = stats[bn]
    tw += w; tl += l
    n = max(1, w + l)
    print('%s: %2dW-%2dL (%.0f%%)  我$%.0f 对$%.0f' % (bn, w, l, 100.0 * w / n, ma / n, mb / n))
print('总: %dW-%dL (%.0f%%)' % (tw, tl, 100.0 * tw / max(1, tw + tl)))
