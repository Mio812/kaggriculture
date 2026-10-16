# 两臂配对显著性。行内高度相关(同一局), 所以两个都报:
#   1) McNemar(逐行)      —— 乐观, 忽略聚类
#   2) 按【局】配对 t 检验 —— 聚类稳健, 这才是承重的那个
import os, sys, glob, re, json
import numpy as np

RUN = '/home/mio/kaggriculture/featrun'
OUT = '/home/mio/kaggriculture/bcdata'


def mcnemar(a, b):
    n01 = int((~a & b).sum()); n10 = int((a & ~b).sum())
    z = (n01 - n10) / np.sqrt(max(1, n01 + n10))
    se = np.sqrt(n01 + n10) / len(a)
    return n01, n10, z, se


def report(tag, fa, fb, groups=None, gname='局'):
    a = np.load(fa); b = np.load(fb)
    assert len(a) == len(b)
    n01, n10, z, se = mcnemar(a, b)
    print('%s  n=%d   A %.4f   B %.4f   差 %+.2fpp' % (tag, len(a), a.mean(), b.mean(), 100 * (b.mean() - a.mean())))
    print('    McNemar(逐行): 只B对 %d / 只A对 %d -> z=%.2f, 配对差 %+.2f ± %.2f pp'
          % (n01, n10, z, 100 * (b.mean() - a.mean()), 100 * se))
    if groups is not None:
        gs = np.unique(groups)
        da = np.array([a[groups == g].mean() for g in gs])
        db = np.array([b[groups == g].mean() for g in gs])
        d = db - da
        t = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
        print('    按%s配对(n=%d, 聚类稳健): B-A = %+.2f ± %.2f pp,  t=%.2f,  B 赢 %d/%d %s'
              % (gname, len(gs), 100 * d.mean(), 100 * d.std(ddof=1) / np.sqrt(len(d)), t,
                 int((d > 0).sum()), len(d), gname))
        print('    逐%s差(pp): %s' % (gname, ' '.join('%+.1f' % (100 * x) for x in np.sort(d))))
    print()


# --- 防退化(自克隆): 验收集 = Av/Bv, 24 局
fs = sorted(glob.glob(OUT + '/Av/*.npz'))
g = np.concatenate([np.full(len(np.load(f)['Y']), i) for i, f in enumerate(fs)])
report('【防退化】克隆 vN22a', RUN + '/correct_A.npy', RUN + '/correct_B.npy', g)

# --- 破局(老师): 复现 train_teacher 的按局切分
fs = sorted(glob.glob(OUT + '/AT/*.npz'))
eps = sorted({re.search(r'g_(\d+)_', os.path.basename(f)).group(1) for f in fs})
perm = np.random.default_rng(7).permutation(len(eps))
va = {eps[i] for i in perm[:max(1, len(eps) // 5)]}
vf = [f for f in fs if re.search(r'g_(\d+)_', os.path.basename(f)).group(1) in va]
g2 = np.concatenate([np.full(len(np.load(f)['Y']), int(re.search(r'g_(\d+)_', os.path.basename(f)).group(1)))
                     for f in vf])
report('【破局】克隆 2728-3021 分席位', RUN + '/tcorrect_A.npy', RUN + '/tcorrect_B.npy', g2)
print('参考: 老师标签命中率 75.6% (映射不进我方候选集的行已整行丢弃) —— 这是外层天花板')
