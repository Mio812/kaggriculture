# engine_feat 自检: 维度 / 死维 / 取值范围 / 单步耗时(vs actTimeout=1s)。
import os, sys, time, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import engine_feat as EF
import kagsim, grand_arena as GA

a = GA.load_agent('/home/mio/kaggriculture/dev/vN22a.py', 'a')
b = GA.load_agent('/home/mio/kaggriculture/dev/vN22a.py', 'b')
g = kagsim.Game(2500001)
rows = []
t_feat = 0.0
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    if i % 3 == 0:
        t0 = time.time()
        rows.append(EF.eng_global(o0, 0, 0))
        t_feat += time.time() - t0
    g.step(a.agent(o0), b.agent(o1))

X = np.array(rows, dtype=np.float64)
print('维度: 声明 ENG_NG=%d  实测=%d  %s' % (EF.ENG_NG, X.shape[1], 'OK' if EF.ENG_NG == X.shape[1] else '!! 不符'))
print('样本 %d 行, 单次 eng_global %.3f ms (actTimeout=1000ms, 每步最多约 12 次 -> %.1f ms/步)'
      % (X.shape[0], 1000 * t_feat / X.shape[0], 12 * 1000 * t_feat / X.shape[0]))

sd = X.std(axis=0)
dead = np.where(sd == 0)[0]
print('恒定维(全局零方差): %d / %d' % (len(dead), X.shape[1]))


def nm(i):
    NB = EF.NB
    if i < 8:  return ['day', 'hour', 'round', 'n_units', 'days_left', 'hires_today', 'next_hire_fib', 'step'][i]
    if i < 12: return ['money', 'opp_money', 'money_diff', 'log_money'][i - 8]
    if i < 12 + NB:     return 'me.b%d' % (i - 12)
    if i < 12 + 2 * NB: return 'op.b%d' % (i - 12 - NB)
    j = i - 12 - 2 * NB
    blk = ['mkinv', 'to_floor', 'dPdq', 'price', 'shed', 'shed_animal', 'seeds', 'shops', 'drain', 'carried']
    sz = [9, 9, 9, 9, 9, 3, 5, 8, 9, 9]
    for nmk, s in zip(blk, sz):
        if j < s: return '%s[%d]' % (nmk, j)
        j -= s
    return 'i%d' % i


if len(dead):
    print('  ->', ', '.join(nm(i) for i in dead[:40]))
print('极值检查(|max| 最大的 8 维, 训练前必须标准化):')
mx = np.abs(X).max(axis=0)
for i in np.argsort(-mx)[:8]:
    print('   %-16s max=%12.1f  mean=%10.2f  sd=%10.2f' % (nm(i), mx[i], X[:, i].mean(), sd[i]))
print('关键新特征抽样(d10 附近一行):')
r = X[X[:, 0] == 10][0] if (X[:, 0] == 10).any() else X[len(X) // 2]
NB = EF.NB
print('   我方 待收现货 sum(yield) 5作物 =', r[12 + 40:12 + 45].tolist())
print('   我方 剩余寿命(天)      5作物 =', [round(v, 1) for v in r[12 + 50:12 + 55]])
print('   我方 动物数 COW/SHEEP/GOOSE  =', r[12 + 70:12 + 73].tolist())
print('   我方 照料银行                =', r[12 + 82:12 + 85].tolist())
print('   对手 动物数 COW/SHEEP/GOOSE  =', r[12 + NB + 70:12 + NB + 73].tolist())
print('   对手 待收现货                =', r[12 + NB + 40:12 + NB + 45].tolist())
print('   对手 空地/杂草              =', r[12 + NB + 90:12 + NB + 92].tolist())
o = 12 + 2 * NB
print('   离地板件数 9              =', r[o + 9:o + 18].tolist())
print('   边际降价 dP/dq 9          =', [round(v, 3) for v in r[o + 18:o + 27]])
