# -*- coding: utf-8 -*-
# 天梯 rows.json 分析:当前分/近 20 局轨迹、按对手分段(细)胜率、负局清单(按对手分降序)、重复对手。用法: python intent/ladder_analyze.py <sub_id> [<sub_id>...]
import sys, json, collections
for sub in sys.argv[1:]:
    R = json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub)); R.sort(key=lambda r: r['end'])
    n = len(R); W = sum(1 for r in R if (r['my_reward'] or 0) > (r['opp_reward'] or 0))
    print('== sub %s: %d 局 %d-%d, 当前分 %.0f, 最近 20 局分轨迹: %s' % (sub, n, W, n - W, R[-1]['my_score'] or 0, ' '.join('%.0f' % (r['my_score'] or 0) for r in R[-20:])))
    bands = [(0, 1400), (1400, 1800), (1800, 2000), (2000, 2200), (2200, 2400), (2400, 2600), (2600, 9999)]
    for lo, hi in bands:
        b = [r for r in R if lo <= (r['opp_score'] or 0) < hi]
        if not b: continue
        w = sum(1 for r in b if (r['my_reward'] or 0) > (r['opp_reward'] or 0))
        print('   对手 %4d-%4d: %2d 局 W %2d (%3.0f%%)  我均钱 %6.0f 对手均钱 %6.0f' % (lo, hi, len(b), w, 100.0 * w / len(b), sum((r['my_reward'] or 0) for r in b) / len(b), sum((r['opp_reward'] or 0) for r in b) / len(b)))
    lost = sorted([r for r in R if (r['my_reward'] or 0) < (r['opp_reward'] or 0)], key=lambda r: -(r['opp_score'] or 0))
    print('   负局 %d(按对手分降序):' % len(lost))
    for r in lost:
        print('     ep %d %s 对手 %.0f 分 sub %s team %s | 我 %6.0f 对手 %6.0f 差 %+6.0f' % (r['ep'], r['end'][5:16], r['opp_score'] or 0, r['opp_sub'], str(r['opp_team'])[:14], r['my_reward'] or 0, r['opp_reward'] or 0, (r['my_reward'] or 0) - (r['opp_reward'] or 0)))
    c = collections.Counter(r['opp_sub'] for r in R); rep = [(s, k) for s, k in c.items() if k >= 2]
    if rep:
        print('   重复对手 sub:', ', '.join('%s×%d(%s)' % (s, k, '-'.join(str(int((r['my_reward'] or 0) > (r['opp_reward'] or 0))) for r in R if r['opp_sub'] == s)) for s, k in sorted(rep, key=lambda x: -x[1])))
