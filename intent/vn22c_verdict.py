# -*- coding: utf-8 -*-
# vN22c 的最终判据 —— 按官方评分函数(胜/负/平), 不按钱差。
import json, os, math, collections
IDX = '/mnt/d/kaggle/data/index'
R = json.load(open(os.path.join(IDX, 'ruler.json')))
pool = R['pool']; n = len(R['base_diffs'])
C = json.load(open(os.path.join(IDX, 'combo_0909.json')))
import glob
name = {}
for d in glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes*'):
    for f in glob.glob(d + '/*.json'):
        name[os.path.basename(f)] = json.load(open(f)).get('name')
NM = [name.get(p[0], '?') for p in pool]

base = C['vN22a']
def binom(k, nn):
    if nn == 0: return 1.0
    pk = math.comb(nn, k) * .5 ** nn
    return min(1.0, sum(math.comb(nn, i) * .5 ** nn for i in range(nn + 1)
                        if math.comb(nn, i) * .5 ** nn <= pk * (1 + 1e-9)))

print('=' * 92)
print('一、McNemar(配对胜负)—— 唯一与官方评分对齐的检验')
print('=' * 92)
for k in C:
    if k == 'vN22a': continue
    a = sum(1 for x, y in zip(C[k], base) if x > 0 >= y)
    bb = sum(1 for x, y in zip(C[k], base) if y > 0 >= x)
    p = binom(min(a, bb), a + bb)
    w = sum(1 for x in C[k] if x > 0)
    print('  %-18s 胜 %2d/68 (%.1f%%)  Δ%+5.1fpp   翻正 %2d / 翻负 %2d  不一致 %2d  p=%.4f  %s'
          % (k, w, 100.*w/n, 100.*(w - 28)/n, a, bb, a + bb, p,
             '★★显著' if p < 0.01 else ('★显著' if p < 0.05 else '不显著')))
print()

print('=' * 92)
print('二、vN22c 的钱去了哪里(评分有效 vs 无效)')
print('=' * 92)
arm = C['vN22c']
buck = collections.OrderedDict([('已赢', []), ('可翻(-8k~0)', []), ('远输(<-8k)', [])])
for b0, a0, nm2 in zip(base, arm, NM):
    key = '已赢' if b0 > 0 else ('可翻(-8k~0)' if b0 > -8000 else '远输(<-8k)')
    buck[key].append((b0, a0, nm2))
for k, v in buck.items():
    gained = sum(1 for b0, a0, _ in v if b0 <= 0 < a0)
    lost = sum(1 for b0, a0, _ in v if b0 > 0 >= a0)
    print('  %-14s %2d 局  Δ钱/层内 %+8.0f   翻正 %2d  翻负 %2d' %
          (k, len(v), sum(a0 - b0 for b0, a0, _ in v) / len(v), gained, lost))
print()

print('=' * 92)
print('三、按对手看:哪些对手被翻过来了')
print('=' * 92)
g = collections.defaultdict(list)
for b0, a0, nm2 in zip(base, arm, NM):
    g[nm2].append((b0, a0))
flip, keep, lostr, still = [], [], [], []
for nm2, v in g.items():
    bw = sum(1 for b0, a0 in v if b0 > 0); aw = sum(1 for b0, a0 in v if a0 > 0)
    row = (nm2, sum(b0 for b0, a0 in v)/len(v), sum(a0 for b0, a0 in v)/len(v), bw, aw)
    (flip if aw > bw else (lostr if aw < bw else (keep if bw == 2 else still))).append(row)
for tag, rows in (('★ 翻过来的对手', flip), ('⛔ 丢掉的对手', lostr),
                  ('原本就赢(守住)', keep), ('仍然输', still)):
    print('  --- %s (%d 个) ---' % (tag, len(rows)))
    for nm2, b0, a0, bw, aw in sorted(rows, key=lambda r: r[2] - r[1], reverse=True):
        print('      %-24s 钱差 %8.0f -> %8.0f  (%+7.0f)  席位胜 %d->%d' % (nm2[:24], b0, a0, a0 - b0, bw, aw))
