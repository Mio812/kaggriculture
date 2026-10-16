# -*- coding: utf-8 -*-
# ⛔ 审计: 68 局尺子里有多少局是【同一局的两份拷贝】?
#    引擎读出的机制: 同槽 SELL/BUY 是锁步同价, 只有 HIRE/BUY_LAND 按玩家顺序原子。
#    => 若某局双方从不在同一步争抢雇工/买地, 换席位结果【必然逐美元相同】。
#    若如此, 真实独立样本量 = 对手数, 不是 68;今天所有 σ 都被高估。
import json, os, math, collections
IDX = '/mnt/d/kaggle/data/index'
R = json.load(open(os.path.join(IDX, 'ruler.json')))
b = R['base_diffs']; pool = R['pool']; n = len(b)
print('ruler.json 自报:', {k: R[k] for k in R if k not in ('pool', 'base_diffs')})
print()

g = collections.defaultdict(dict)
for (tape, seat, blk), d in zip(pool, b):
    g[tape][seat] = d
same = [t for t, v in g.items() if len(v) == 2 and abs(list(v.values())[0] - list(v.values())[1]) < 1e-9]
diff = [t for t, v in g.items() if len(v) == 2 and abs(list(v.values())[0] - list(v.values())[1]) >= 1e-9]
print('对手数 %d;双席【逐美元完全相同】%d 个, 不同 %d 个' % (len(g), len(same), len(diff)))
print('=> 68 局里有 %d 局是纯拷贝, 真实独立局数 = %d' % (len(same), n - len(same)))
print()

def se_flat(v):
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1) / len(v))

def se_clust(v, keys):
    gg = collections.defaultdict(list)
    for x, k in zip(v, keys):
        gg[k].append(x)
    m = [sum(x) / len(x) for x in gg.values()]
    return se_flat(m), len(m)

TAPE = [p[0] for p in pool]
print('=' * 88)
print('对【今天两个幸存者】重算 σ —— 扁平(错) vs 按对手聚类(对)')
print('=' * 88)
FILES = {'planner_L': 'planner_ruler_0909.json'}
for arm, fn in FILES.items():
    d = json.load(open(os.path.join(IDX, fn)))
    bk = list(d)[0]
    delta = [x - y for x, y in zip(d[arm], d[bk])]
    m = sum(delta) / len(delta)
    s1 = se_flat(delta)
    s2, k = se_clust(delta, TAPE)
    print('%-12s 钱差提升 %+7.0f' % (arm, m))
    print('   扁平 n=68 :  SE %6.0f   %.2fσ   MDE(2.8σ) %6.0f' % (s1, m / s1, 2.8 * s1))
    print('   聚类 k=%-2d :  SE %6.0f   %.2fσ   MDE(2.8σ) %6.0f   <= 真值' % (k, s2, m / s2, 2.8 * s2))
    print('   σ 被高估 %.2f 倍' % (s2 / s1))
    nz = sum(1 for x in delta if abs(x) > 1e-9)
    print('   实际改变了结果的局: %d/68 (%.0f%%)' % (nz, 100.0 * nz / 68))
