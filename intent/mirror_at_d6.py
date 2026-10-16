# -*- coding: utf-8 -*-
# 0925: 第 144 步(d6)双方农场是否「镜像」—— 用 knife 记录的双方动作重放到 step 144, 比较双方 tiles(直接 / 左右镜像 / 上下镜像)与农夫位置、钱;
#   再按「镜像 / 非镜像」分组, 比较同一局 h20(判断层)与裸底盘的胜负(同网格同种子同席位配对)。
#   用法: python intent/mirror_at_d6.py <h20_knife_dir> <bare_knife_dir>
import sys, json, glob, os, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
def load(d):
    return {(r['seed'], r['opp_seat']): r for r in (json.load(open(f)) for f in sorted(glob.glob(os.path.join(d, 'knife_*.json'))))}
def cell(c):
    if not isinstance(c, dict): return c
    return (c.get('kind'), c.get('crop') or c.get('animal') or c.get('building'), c.get('planted_day'), c.get('placed_day'), c.get('yield_units'))
def state_at(r, T):
    A = r['acts']; acts = [A['0'], A['1']]
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed'])
    for t in range(T): g.step(acts[0][t], acts[1][t])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    return f
def mirror_kind(f, me):
    a = [[cell(c) for c in row] for row in f[me]['tiles']]; b = [[cell(c) for c in row] for row in f[1 - me]['tiles']]
    if a == b: return 'same'
    if a == [row[::-1] for row in b]: return 'lr'
    if a == b[::-1]: return 'ud'
    diff = sum(1 for y in range(10) for x in range(10) if a[y][x] != b[y][x])
    return 'diff%d' % min(diff, 99)
H, B = load(sys.argv[1]), load(sys.argv[2])
ks = sorted(set(H) & set(B)); rows = []
for k in ks:
    f = state_at(B[k], 144)        # 裸底盘局在 d6 的状态(判断层在 144 步才首次再选, 144 前两局同动作)
    m = mirror_kind(f, B[k]['me'])
    rows.append((k, m, H[k]['margin_me'] > 0, B[k]['margin_me'] > 0, f[B[k]['me']]['money'] - f[1 - B[k]['me']]['money']))
c = collections.Counter(('mirror' if r[1] in ('same', 'lr', 'ud') else 'nonmirror') for r in rows)
print('%s | %d 局配对 | d6 状态: %s' % (os.path.basename(sys.argv[1].rstrip('/')), len(rows), dict(collections.Counter(r[1] if r[1] in ('same', 'lr', 'ud') else ('diff<=5' if int(r[1][4:]) <= 5 else 'diff>5') for r in rows))))
for grp in ('mirror', 'nonmirror'):
    G = [r for r in rows if ('mirror' if r[1] in ('same', 'lr', 'ud') else 'nonmirror') == grp]
    if not G: continue
    h = sum(r[2] for r in G); b = sum(r[3] for r in G); oh = sum(1 for r in G if r[2] and not r[3]); ob = sum(1 for r in G if r[3] and not r[2])
    print('  %-9s %3d 局: h20 胜 %d (%.1f%%) · 裸底盘胜 %d (%.1f%%) | 只 h20 赢 %d / 只裸赢 %d' % (grp, len(G), h, 100 * h / len(G), b, 100 * b / len(G), oh, ob))
import statistics as st
M = [r for r in rows if r[1] in ('same', 'lr', 'ud')]
for nm, G in (('裸底盘赢', [r for r in M if r[3]]), ('裸底盘输', [r for r in M if not r[3]])):
    xs = sorted(r[4] for r in G)
    if xs: print('  d6 钱差(我-对手) %s %d 局: 中位 %+.0f  [min %+.0f, p25 %+.0f, p75 %+.0f, max %+.0f]  >0 占 %d' % (nm, len(xs), st.median(xs), xs[0], xs[len(xs)//4], xs[3*len(xs)//4], xs[-1], sum(1 for x in xs if x > 0)))

