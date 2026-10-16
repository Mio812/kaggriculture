"""训练后的补充分析: 把 age(离分支步数)/ 变体 的 MAE 从「日」的混淆里拆出来。
(机械地板纪律: age=0 的状态天然都在早期日, 早期日 MAE 本来就高 ⇒ 必须在日桶内比。)"""
import os, sys, pickle
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import features as F

d = np.load('/mnt/d/kaggle/data/vlab/vdata_v1.npz')
X, ym, yo = d['X'], d['y_me'], d['y_opp']
day, opp, seed, var, age = d['day'], d['opp'], d['seed'], d['variant'], d['age']
import json
ho = set(json.load(open(os.path.join(HERE, 'split_v1.json')))['holdout_towns'])
va = np.array([int(s) in ho for s in seed])
M = pickle.load(open(os.path.join(HERE, 'vmodel_v1_trainonly.pkl'), 'rb'))
p_me = M['me'].predict(X[va]); p_opp = M['opp'].predict(X[va])
Y, D, A, V, O = ym[va], day[va], age[va], var[va], opp[va]
E = np.abs(p_me - Y)

print('=== V(y_me) MAE: 日桶 x 离分支步数(拆混淆) ===')
AB = [(0, 0), (1, 48), (49, 168), (169, 336), (337, 800)]
print('%-10s' % 'day' + ''.join('%14s' % ('age %d-%d' % ab) for ab in AB))
for lo, hi in ((3, 9), (10, 17), (18, 27)):
    row = '%-10s' % ('d%d-%d' % (lo, hi))
    for alo, ahi in AB:
        k = (D >= lo) & (D <= hi) & (A >= alo) & (A <= ahi)
        row += '%14s' % (('%.0f(%d)' % (E[k].mean(), k.sum())) if k.sum() >= 30 else '-')
    print(row)

print()
print('=== V(y_me) MAE: 日桶 x 变体族(拆混淆) ===')
VB = [('base', V == 0), ('W1 x16', (V >= 1) & (V <= 16)), ('knob cand', V >= 17)]
print('%-10s' % 'day' + ''.join('%16s' % nm for nm, _ in VB))
for lo, hi in ((3, 9), (10, 17), (18, 27)):
    row = '%-10s' % ('d%d-%d' % (lo, hi))
    for nm, m in VB:
        k = (D >= lo) & (D <= hi) & m
        row += '%16s' % (('%.0f(%d)' % (E[k].mean(), k.sum())) if k.sum() >= 30 else '-')
    print(row)

print()
print('=== 标签本身的尺度(相对误差参考) ===')
print('%-10s %8s %10s %10s %10s %10s' % ('day', 'n', 'y_me均值', 'y_me标准差', 'V MAE', 'MAE/std'))
for lo, hi in ((3, 9), (10, 17), (18, 27)):
    k = (D >= lo) & (D <= hi)
    print('%-10s %8d %10.0f %10.0f %10.0f %10.2f' % ('d%d-%d' % (lo, hi), k.sum(), Y[k].mean(), Y[k].std(), E[k].mean(), E[k].mean() / Y[k].std()))
k = np.ones(len(Y), bool)
print('%-10s %8d %10.0f %10.0f %10.0f %10.2f' % ('ALL', k.sum(), Y.mean(), Y.std(), E.mean(), E.mean() / Y.std()))

print()
print('=== 同一局(城,对手,变体,分支)内相邻状态的相关性提醒 ===')
print('留出行 %d 来自 %d 个 job(一个 job = 一条续跑轨迹)' % (va.sum(), len(set(zip(seed[va].tolist(), opp[va].tolist(), var[va].tolist(), d['branch'][va].tolist())))))
