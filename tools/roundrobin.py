# 循环对战: 全员互打(每对 seeds x 双席), 输出胜负矩阵 + 总分 + 场均钱
import sys, os, itertools
from kaggle_environments import make

DEV = '/home/mio/kaggriculture/dev'
AGENTS = ['vG_gold_rian134.py', 'vT_kenjo158.py', 'vIM.py', 'vN6.py', 'v28.py', 'v25a.py']
SEEDS = [1100000, 1100001]
wins = {a: 0 for a in AGENTS}
money = {a: [] for a in AGENTS}
h2h = {(a, b): [0, 0] for a in AGENTS for b in AGENTS if a != b}
for a, b in itertools.combinations(AGENTS, 2):
    for seed in SEEDS:
        for order in (0, 1):
            pair = [a, b] if order == 0 else [b, a]
            env = make('kaggriculture', configuration={'seed': seed})
            env.run([os.path.join(DEV, p) for p in pair])
            r = [st['reward'] or 0 for st in env.state]
            ra, rb = (r[0], r[1]) if order == 0 else (r[1], r[0])
            money[a].append(ra); money[b].append(rb)
            if ra > rb: wins[a] += 1; h2h[(a, b)][0] += 1
            elif rb > ra: wins[b] += 1; h2h[(a, b)][1] += 1
    print('%s vs %s: %d-%d' % (a[:14], b[:14], h2h[(a, b)][0], h2h[(a, b)][1]), flush=True)

print()
print('==== 循环赛总榜(每人 %d 局)====' % (4 * (len(AGENTS) - 1)))
for a in sorted(AGENTS, key=lambda x: -wins[x]):
    print('%-20s %2d胜  场均$%.0f' % (a[:-3], wins[a], sum(money[a]) / max(1, len(money[a]))))
print()
print('==== 交叉矩阵(行 vs 列, 胜-负)====')
names = [a[:-3][:12] for a in AGENTS]
print(' ' * 14 + ' '.join('%-8s' % n[:8] for n in names))
for a in AGENTS:
    row = []
    for b in AGENTS:
        if a == b: row.append('   --   ')
        else:
            k = (a, b) if (a, b) in h2h else (b, a)
            w, l = h2h[k] if k == (a, b) else (h2h[k][1], h2h[k][0])
            row.append('  %d-%d   ' % (w, l))
    print('%-14s%s' % (a[:-3][:12], ''.join(row)))
