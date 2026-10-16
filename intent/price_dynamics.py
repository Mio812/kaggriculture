# USER 0908:「价格是动态的,每局对手的操作不一样,价格变化也不一样」
# => 我那个「多卖 401 件麦 ≈ +$10k」是按静态 $25 算的, 必须用数据检验。三问:
#   P1 他们【实际】每件收到多少? 跨 52 局波动多大? (逐日成交均价, 不是我假设的基价)
#   P2 哪些品类的价格环境真的稳定? (跨局 CV + 局内早晚衰减)
#   P3 多卖 401 件麦的【边际】收入是多少? 用引擎精确价格公式沿真实库存轨迹积分, 不做线性外推。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import engine_feat as EF

z = np.load('/mnt/d/kaggle/data/intent/top_plans.npz', allow_pickle=True)
A, COLS = z['A'], [str(c) for c in z['cols']]
ci = {c: i for i, c in enumerate(COLS)}
ITEMS = EF.ENG_ITEMS
seats = sorted(set(map(tuple, A[:, :2].astype(int))))

print('=== P1/P2 实际成交均价:跨 %d 个顶尖席位 ===' % len(seats))
print('%-12s %9s %9s %8s %9s %9s   %s' % ('品类', '实际$/件', '跨局SD', '跨局CV', '前半段$', '后半段$', '局内衰减'))
REAL = {}
for it in ITEMS:
    per = []
    early = []
    late = []
    for e, s in seats:
        m = (A[:, 0] == e) & (A[:, 1] == s)
        q = A[m, ci['sold_' + it]]
        p = A[m, ci['avgpx_' + it]]
        d = A[m, ci['day']]
        tot = q.sum()
        if tot < 5:
            continue
        per.append((q * p).sum() / tot)
        for sel, acc in ((d < 15, early), (d >= 15, late)):
            qq, pp = q[sel], p[sel]
            if qq.sum() >= 3:
                acc.append((qq * pp).sum() / qq.sum())
    if len(per) < 5:
        continue
    per = np.array(per)
    REAL[it] = per.mean()
    e_, l_ = (np.mean(early) if early else float('nan')), (np.mean(late) if late else float('nan'))
    print('%-12s %9.1f %9.1f %8.2f %9.1f %9.1f   %+.0f%%  (n=%d 席)' % (
        it, per.mean(), per.std(), per.std() / max(1e-9, per.mean()), e_, l_,
        100 * (l_ / e_ - 1) if e_ == e_ and e_ > 0 else float('nan'), len(per)))

print()
print('=== P2b 市场库存跨局波动(价格环境本身有多不一样)===')
print('%-12s %11s %11s %11s   %s' % ('品类', 'd12库存-I0', 'd20库存-I0', 'd28库存-I0', 'd20 跨局SD'))
for it in ITEMS:
    r = []
    for d in (12, 20, 28):
        v = A[A[:, ci['day']] == d, ci['mkinv_' + it]]
        r.append(v.mean() if len(v) else float('nan'))
    sd = A[A[:, ci['day']] == 20, ci['mkinv_' + it]].std()
    print('%-12s %11.0f %11.0f %11.0f   %11.0f' % (it, r[0], r[1], r[2], sd))

print()
print('=== P3 多卖 401 件小麦的【边际】收入(引擎精确公式,沿真实库存轨迹) ===')
# 沿顶尖局观测到的每日小麦库存, 逐件积分: 第 k 件的价格 = _price(WHEAT, inv_at_that_day + k)
inv20 = A[A[:, ci['day']] == 20, ci['mkinv_WHEAT']] + EF._I0
print('  d20 小麦库存:均 %.0f,跨局 SD %.0f,范围 [%.0f, %.0f](I0=10000)'
      % (inv20.mean(), inv20.std(), inv20.min(), inv20.max()))


def marginal(item, add, inv0):
    """在库存 inv0 处再卖 add 件的总收入 与 平均每件。"""
    tot = 0.0
    for k in range(int(add)):
        tot += EF._price(item, inv0 + k)
    return tot, tot / max(1, add)


print('%-14s %12s %12s %12s' % ('库存起点', '401件总收入', '均$/件', 'vs 静态基价'))
for lab, inv0 in (('最低库存局', inv20.min()), ('中位局', np.median(inv20)),
                  ('最高库存局', inv20.max()), ('I0=10000', 10000)):
    tot, avg = marginal('WHEAT', 401, inv0)
    print('%-14s %12.0f %12.1f %12s' % ('%s(%.0f)' % (lab, inv0), tot, avg, '%.1f' % EF._price('WHEAT', inv0)))
print()
print('  对照:同样多卖 401 件【草莓】(弹性品)')
inv20s = A[A[:, ci['day']] == 20, ci['mkinv_STRAWBERRY']] + EF._I0
for lab, inv0 in (('中位局', np.median(inv20s)),):
    tot, avg = marginal('STRAWBERRY', 401, inv0)
    print('  %-12s 401件总收入 %10.0f  均 %.1f/件  (起点价 %.1f)'
          % ('%s(%.0f)' % (lab, inv0), tot, avg, EF._price('STRAWBERRY', inv0)))

print()
print('=== P3b 对手能把小麦价打到什么程度(最坏情况)===')
for extra in (0, 200, 500, 1000, 2000):
    p = EF._price('WHEAT', np.median(inv20) + extra)
    print('  对手额外倾销 %5d 件小麦 -> 麦价 %6.1f' % (extra, p))
