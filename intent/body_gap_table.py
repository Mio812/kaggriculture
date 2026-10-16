# -*- coding: utf-8 -*-
# 真局差距逐品类汇总(0915):11 负局 d9 接管, 实际录带 vs 本体(当前配置), 逐品类 产/卖 均值与钱。用法: WATER_ALL=0 LIVE_PRICE=1 ... python intent/body_gap_table.py
import os, sys, json, subprocess, re, collections
EPS = "108897962 108904288 108907441 108929375 108932506 108942978 108943999 109059478 109023200 109055172 108958056".split()
rows = []
for e in EPS:
    out = subprocess.run([sys.executable, '/mnt/d/kaggle/kaggriculture/intent/body_hindsight_dbg2.py', '/mnt/d/kaggle/data/ladder_56229425/%s.json' % e], capture_output=True, text=True, env=dict(os.environ, T0='216')).stdout
    d = {}
    for line in out.splitlines():
        m = re.match(r"final actual my (\d+) opp (\d+) \| body my (\d+) opp (\d+)", line)
        if m: d['fin'] = tuple(map(float, m.groups()))
        for key in ('produced actual', 'produced body', 'sold actual', 'sold body'):
            if line.startswith(key):
                d[key] = eval(line.split(':', 1)[1].split('rev')[0].strip())
                if 'rev' in line:
                    mm = re.search(r"rev (\d+) spend (\d+)", line); d[key + ' rev'] = (float(mm.group(1)), float(mm.group(2)))
    if 'fin' in d: rows.append(d)
n = len(rows); print('局数 %d 配置 %s' % (n, {k: os.environ.get(k) for k in ('WATER_ALL', 'LIVE_PRICE', 'FEED_PRICE', 'PK_WEIGHT', 'SLACK', 'SELL_HOURLY') if os.environ.get(k)}))
f = [r['fin'] for r in rows]
print('均值 钱: 实际 我 %.0f 对 %.0f 差 %+.0f | 本体 我 %.0f 对 %.0f 差 %+.0f' % (sum(x[0] for x in f) / n, sum(x[1] for x in f) / n, sum(x[0] - x[1] for x in f) / n, sum(x[2] for x in f) / n, sum(x[3] for x in f) / n, sum(x[2] - x[3] for x in f) / n))
items = ('WHEA', 'CARR', 'STRA', 'MELO', 'EGG', 'MILK', 'WOOL', 'FERT')
for key in ('produced', 'sold'):
    a = collections.Counter(); b = collections.Counter()
    for r in rows:
        for it in items: a[it] += r[key + ' actual'].get(it, 0) / n; b[it] += r[key + ' body'].get(it, 0) / n
    print('%-8s 实际/本体: ' % key + '  '.join('%s %.0f/%.0f' % (it, a[it], b[it]) for it in items))
ra = [r['sold actual rev'] for r in rows]; rb = [r['sold body rev'] for r in rows]
print('收入 实际 %.0f 本体 %.0f | 支出 实际 %.0f 本体 %.0f' % (sum(x[0] for x in ra) / n, sum(x[0] for x in rb) / n, sum(x[1] for x in ra) / n, sum(x[1] for x in rb) / n))
