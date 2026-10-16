# -*- coding: utf-8 -*-
# 策略变量 → 对强者胜率(拼接闸头对头)/ 旧池胜率 的关联:哪些策略变量预测「打得过强变体」。
# 样本 = 3,517 条 feelB 拼接带(后半程来自各家录带), 目标 = splice_feelB_elite.json(vs 80 条各支最强代表, K=2)与 splice_feelB_k2.json(旧池 137, K=2)。
import os, json, numpy as np
IDX = '/mnt/d/kaggle/data/index'
L = {r['key']: r for r in json.load(open(IDX + '/strategy_ledger.json'))}
E = {os.path.basename(r['cand'])[:-5]: r['winrate'] for r in json.load(open(IDX + '/splice_feelB_elite.json'))}
K2 = {os.path.basename(r['cand'])[:-5]: r['winrate'] for r in json.load(open(IDX + '/splice_feelB_k2.json'))}
P = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')


def feats(r):
    d = r['days']
    def s(day, key, idx=None):
        x = d[day]['s']
        if not x:
            return np.nan
        v = x[key]
        return v[idx] if idx is not None else v
    late = d[15:]
    return {
        'd12 畜群': s(12, 'animals') if False else (sum(d[12]['s']['animals']) if d[12]['s'] else np.nan),
        'd12 鹅': s(12, 'animals', 2), 'd12 草莓格': s(12, 'crops', 1), 'd12 麦格': s(12, 'crops', 0), 'd20 麦格': s(20, 'crops', 0), 'd20 草莓格': s(20, 'crops', 1),
        'd15 现金k': s(15, 'money') / 1000.0 if d[15]['s'] else np.nan, 'd20 现金k': s(20, 'money') / 1000.0 if d[20]['s'] else np.nan,
        '雇工总': sum(x['hires'] for x in d), '买肥总': sum(x['buy_fert'] for x in d), '买饲料总': sum(x['buy_feed'] for x in d),
        '卖毛总': sum(x['sell'][4] for x in d), '卖奶总': sum(x['sell'][3] for x in d), '卖莓总': sum(x['sell'][1] for x in d), '卖蛋总': sum(x['sell'][5] for x in d),
        '卖肥总': sum(x['sell'][6] for x in d), '卖麦总': sum(x['sell'][0] for x in d), '卖萝卜总': sum(x['sell'][7] for x in d),
        'd15-29 日均卖莓': sum(x['sell'][1] for x in late) / 15.0, 'd15-29 日均卖奶': sum(x['sell'][3] for x in late) / 15.0, 'd15-29 日均雇工': sum(x['hires'] for x in late) / 15.0,
        '估计总收入k': sum(sum(x['rev']) for x in d) / 1000.0,
    }


rows = []
for k, e in E.items():
    r = L.get(k)
    if not r or k not in K2:
        continue
    f = feats(r); f['_elite'] = e; f['_k2'] = K2[k]; rows.append(f)
names = [n for n in rows[0] if not n.startswith('_')]
X = np.array([[r[n] for n in names] for r in rows], dtype=float)
ye = np.array([r['_elite'] for r in rows]); yk = np.array([r['_k2'] for r in rows])
ok = ~np.isnan(X).any(axis=1); X, ye, yk = X[ok], ye[ok], yk[ok]
print('样本 %d 条拼接带(后半程 = 各家录带);目标 = 对 80 条强代表胜率(elite) / 旧池胜率(K2)' % len(ye))
print('%-16s %8s %8s | %10s %10s | %s' % ('策略变量', 'r(elite)', 'r(K2)', 'elite前10%中位', '后10%中位', '(前 = 对强者胜率前 10% 的拼接带)'))
oe = np.argsort(-ye); top = oe[:len(oe) // 10]; bot = oe[-len(oe) // 10:]
res = []
for j, n in enumerate(names):
    x = X[:, j]
    if x.std() == 0:
        continue
    re = np.corrcoef(x, ye)[0, 1]; rk = np.corrcoef(x, yk)[0, 1]
    res.append((abs(re), n, re, rk, np.median(x[top]), np.median(x[bot])))
for _a, n, re, rk, mt, mb in sorted(res, reverse=True):
    print('%-16s %+8.2f %+8.2f | %10.1f %10.1f' % (n, re, rk, mt, mb))
# 多元线性(标准化)看独立贡献
Z = (X - X.mean(0)) / (X.std(0) + 1e-9); Z = np.c_[Z, np.ones(len(Z))]
b, *_ = np.linalg.lstsq(Z, ye, rcond=None)
pred = Z @ b; r2 = 1 - ((ye - pred) ** 2).sum() / ((ye - ye.mean()) ** 2).sum()
print('多元线性 R² = %.2f;标准化系数前 8:' % r2)
for j in np.argsort(-np.abs(b[:-1]))[:8]:
    print('   %-16s %+.3f' % (names[j], b[j]))
print('elite 前 10%% 的拼接带对强者胜率中位 %.1f%%, 对旧池 %.1f%%;后 10%%:%.1f%% / %.1f%%' % (100 * np.median(ye[top]), 100 * np.median(yk[top]), 100 * np.median(ye[bot]), 100 * np.median(yk[bot])))
