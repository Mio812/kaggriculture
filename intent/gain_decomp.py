# -*- coding: utf-8 -*-
# 决定性诊断: 一个改动的钱差提升, 有多少落在【已经决定的局】(=对评分零贡献)?
#   官方: 只认 胜/负/平。=> 已赢局再多赚 / 已输局少输一点, 评分收益 = 0。
import json, os, collections
IDX = '/mnt/d/kaggle/data/index'
R = json.load(open(os.path.join(IDX, 'ruler.json')))
base = R['base_diffs']; pool = R['pool']; n = len(base)

def report(name, arm):
    delta = [a - b for a, b in zip(arm, base)]
    buckets = collections.OrderedDict([('已赢(base>0)', []), ('可翻(-8000<base<=0)', []),
                                       ('无望(base<=-8000)', [])])
    for b0, d in zip(base, delta):
        k = '已赢(base>0)' if b0 > 0 else ('可翻(-8000<base<=0)' if b0 > -8000 else '无望(base<=-8000)')
        buckets[k].append((b0, d))
    print('=' * 88)
    print('%s : 钱差提升 %+.0f/局' % (name, sum(delta) / n))
    print('=' * 88)
    print('%-22s %5s %12s %12s   %s' % ('分层', '局数', 'Δ钱/全池', 'Δ钱/层内', '实际翻盘'))
    for k, v in buckets.items():
        if not v: continue
        flips = sum(1 for b0, d in v if (b0 > 0) != (b0 + d > 0))
        gained = sum(1 for b0, d in v if b0 <= 0 < b0 + d)
        lost = sum(1 for b0, d in v if b0 > 0 >= b0 + d)
        print('%-22s %5d %12.0f %12.0f   翻正 %d / 翻负 %d' %
              (k, len(v), sum(d for _, d in v) / n, sum(d for _, d in v) / len(v), gained, lost))
    dead = sum(d for b0, d in buckets['已赢(base>0)']) + sum(d for b0, d in buckets['无望(base<=-8000)'])
    live = sum(d for b0, d in buckets['可翻(-8000<base<=0)'])
    tot = dead + live
    print()
    print('  评分上【无效】的钱: %+.0f/局 (%.0f%% 的总提升)' % (dead / n, 100.0 * dead / tot if tot else 0))
    print('  评分上【有效】的钱: %+.0f/局 (%.0f%%)' % (live / n, 100.0 * live / tot if tot else 0))
    W0 = sum(1 for x in base if x > 0); W1 = sum(1 for x in arm if x > 0)
    print('  胜率 %.1f%% -> %.1f%%  (%+d 局)' % (100.0*W0/n, 100.0*W1/n, W1 - W0))
    print()

for fn, arms in [('planner_ruler_0909.json', ['planner_L']),
                 ('occ_ladder_0908.json', ['drop_k=0.05', 'drop_k=0.0']),
                 ('ruler_net_0907.json', ['wide_rulesA'])]:
    d = json.load(open(os.path.join(IDX, fn)))
    for a in arms:
        report(a, d[a])
