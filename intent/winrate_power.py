# -*- coding: utf-8 -*-
# 尺子在【真判据(胜负)】上还剩多少分辨力? 以及钱差改进能不能换成胜。
import json, math, os
IDX = '/mnt/d/kaggle/data/index'
R = json.load(open(os.path.join(IDX, 'ruler.json')))
b = R['base_diffs']; n = len(b)
pool = R['pool']

print('=' * 84)
print('一、逐局钱差的分布 —— 「翻盘带」有多宽')
print('=' * 84)
a = sorted(b)
print('分位:  min %8.0f  p10 %8.0f  p25 %8.0f  中位 %8.0f  p75 %8.0f  p90 %8.0f  max %8.0f'
      % (a[0], a[int(.1*n)], a[int(.25*n)], a[n//2], a[int(.75*n)], a[int(.9*n)], a[-1]))
print('均值 %8.0f   |diff| 中位 %8.0f   |diff| 均值 %8.0f' %
      (sum(b)/n, sorted(abs(x) for x in b)[n//2], sum(abs(x) for x in b)/n))
print()
print('%10s %8s %8s   %s' % ('翻盘带 ±T', '带内局数', '占比', '=> 一个「均匀 +T 钱」的改动最多能拿到的胜率增量'))
for T in (1000, 2000, 3000, 5000, 6000, 10000, 20000, 40000):
    inband = [x for x in b if -T < x <= 0]          # 只有【现在输、差距 < T】的才可能被翻过来
    print('%10d %8d %7.1f%%   最多 +%.1fpp' % (T, len(inband), 100.0*len(inband)/n, 100.0*len(inband)/n))
print()
print('  注: 上表是【上界】—— 假定改动在每一局都恰好带来 +T 且从不伤害已赢的局。')
print()

print('=' * 84)
print('二、钱差均值被谁主导 —— 重尾检查')
print('=' * 84)
s = sorted(b, key=abs, reverse=True)
tot = sum(abs(x) for x in b)
for k in (1, 3, 5, 10):
    print('  |diff| 最大的 %2d 局占总绝对钱差的 %5.1f%%   (它们的净贡献 %+8.0f/局)'
          % (k, 100.0*sum(abs(x) for x in s[:k])/tot, sum(s[:k])/n))
print('  => 钱差均值 %.0f 里, 前 5 局贡献 %+.0f;剩下 63 局贡献 %+.0f'
      % (sum(b)/n, sum(s[:5])/n, sum(s[5:])/n))
print()

print('=' * 84)
print('三、McNemar 在 n=68 上的真实 MDE(胜率轴)')
print('=' * 84)
# 实测不一致率: planner 9/68, drop_k=0.05 9/68, drop_k=0 5/68  => 典型 ~13%
for disc_rate in (0.10, 0.13, 0.20, 0.35, 0.50):
    nd = disc_rate * n
    # McNemar 近似: z = (a-b)/sqrt(a+b);  胜率差 = (a-b)/n
    # 需 |a-b| >= 1.96*sqrt(nd)  => 胜率差 >= 1.96*sqrt(nd)/n
    mde = 100.0 * 1.96 * math.sqrt(nd) / n
    # 80% power 版本(2.8σ)
    mde80 = 100.0 * 2.8 * math.sqrt(nd) / n
    print('  不一致率 %4.0f%% (%4.1f 局)  =>  α=.05 可测最小胜率差 %5.1fpp   80%% power %5.1fpp'
          % (100*disc_rate, nd, mde, mde80))
print()
print('  实测: planner_L 不一致 9/68(13.2%%) => 需 ≥ %.1fpp 才显著, 实得 +4.4pp。'
      % (100.0*1.96*math.sqrt(0.132*n)/n))
print()

print('=' * 84)
print('四、要多少局才能测出 +5pp 胜率')
print('=' * 84)
for dr in (0.13, 0.20, 0.35):
    for tgt in (3.0, 5.0, 8.0):
        # n 使得 2.8*sqrt(dr*n)/n <= tgt/100
        need = (2.8 / (tgt/100.0)) ** 2 * dr
        print('  不一致率 %2.0f%%, 目标 %+.0fpp:  需 %6.0f 局' % (100*dr, tgt, need))
    print()
