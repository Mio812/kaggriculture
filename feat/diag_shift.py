# 一测定音: 坍缩到底是【多重度解码病】还是【分布漂移(BC 复合误差)】?
#   在【老师状态】上(验收集, 网络训练时见过的分布)看它的预测类型分布;
#   与它在【自己 rollout 状态】上的分布对比(diag_v2 已给出)。
# 若在老师状态上分布正常、只在自走状态上崩 => 分布漂移, 逆频加权治不了, 要 DAgger/on-policy。
import os, sys, glob, re, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(4)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import collect as CL

RUN = '/home/mio/kaggriculture/featrun'
OUT = '/home/mio/kaggriculture/bcdata'
z = np.load('/mnt/d/kaggle/data/eng_net_teach_W.npz')
m = {k: z[k].astype(np.float32) for k in
     ('g0W', 'g0b', 'g1W', 'g1b', 'c0W', 'c0b', 'h0W', 'h0b', 'h1W', 'h1b', 'gmu', 'gsd', 'cmu', 'csd')}
NK = len(CL.KINDS)

# 复现 train_teacher 的按局切分, 只用验收局
fs = sorted(glob.glob('%s/WT/*.npz' % OUT))
eps = sorted({re.search(r'g_(\d+)_', os.path.basename(f)).group(1) for f in fs})
va = {eps[i] for i in np.random.default_rng(7).permutation(len(eps))[:max(1, len(eps) // 5)]}
vf = [f for f in fs if re.search(r'g_(\d+)_', os.path.basename(f)).group(1) in va]

pred = collections.Counter()
lab = collections.Counter()
top1 = n = 0
for f in vf:
    d = np.load(f)
    G, C, off, Y = d['G'], d['C'].astype(np.float32), d['off'], d['Y']
    g = (G - m['gmu']) / m['gsd']
    gz = np.maximum(0, np.maximum(0, g @ m['g0W'] + m['g0b']) @ m['g1W'] + m['g1b'])
    Cn = (C - m['cmu']) / m['csd']
    cz = np.maximum(0, Cn @ m['c0W'] + m['c0b'])
    tail = cz @ m['h0W'][128:]
    gp = gz @ m['h0W'][:128] + m['h0b']
    kind_idx = C[:, :NK].argmax(1)          # 候选的动作类型 = kind one-hot
    for i in range(len(Y)):
        a, b = off[i], off[i + 1]
        u = np.maximum(0, tail[a:b] + gp[i])
        s = (u @ m['h1W'] + m['h1b'])[:, 0]
        j = int(s.argmax())
        pred[CL.KINDS[kind_idx[a + j]]] += 1
        lab[CL.KINDS[kind_idx[a + int(Y[i])]]] += 1
        top1 += (j == int(Y[i]))
        n += 1

print('老师状态(验收集) n=%d 行, top-1 %.4f' % (n, top1 / n))
print('%-22s %9s %9s' % ('动作类型', '老师标签‰', '网络预测‰'))
tot = float(n)
for k, v in lab.most_common(12):
    print('%-22s %9.0f %9.0f' % (k, 1000 * v / tot, 1000 * pred.get(k, 0) / tot))
extra = [k for k in pred if k not in lab]
for k in extra:
    print('%-22s %9.0f %9.0f   <- 老师从不做, 网络却选' % (k, 0.0, 1000 * pred[k] / tot))
tv = 0.5 * sum(abs(pred.get(k, 0) - lab.get(k, 0)) for k in set(pred) | set(lab)) / tot
print('\n在【老师状态】上, 预测类型分布与标签的总变差 = %.3f' % tv)
print('对照: 在【自走状态】上是 0.842(diag_v2)')
print('=> 若这里很小而自走时很大, 病是【分布漂移】, 逆频加权治不了。')
