# -*- coding: utf-8 -*-
# 人群主干血统(d6 键 8ce01e427b/ec858a3b58 = vT7 本尊)在天梯上的落点, 用 tapes_all 文件头里的 avg_score(该局双方分均值 ≈ 匹配段)当分段:
#   血统占比 / 血统胜率 / 血统对血统、对非血统的胜率, 按段列出。只读每个文件前 800 字节(元数据在 tape 之前)。
import os, re, json, glob, collections
IDX = '/mnt/d/kaggle/data/index'; AN = '/mnt/d/kaggle/data/analysis'
K144 = '8ce01e427b/ec858a3b58'
S = json.load(open(IDX + '/tape_states.json'))
key = {k: (v['144']['tiles_nw'] + '/' + v['144']['farmer']) for k, v in S.items() if v.get('144')}
recs = []
for f in glob.glob(AN + '/tapes_all/*.json'):
    h = open(f, 'rb').read(900).decode('utf-8', 'ignore')
    m = {k: re.search(r'"%s": ?("?)([^,"}]+)' % k, h) for k in ('ep', 'seat', 'won', 'avg_score', 'min_score', 'day', 'bank', 'opp_bank')}
    if not all(m.values()): continue
    ep = m['ep'].group(2); s = int(m['seat'].group(2)); won = int(m['won'].group(2)); sc = float(m['avg_score'].group(2)); mn = float(m['min_score'].group(2))
    k = key.get('%s_s%d' % (ep, s)); ok = key.get('%s_s%d' % (ep, 1 - s))
    if k is None: continue
    recs.append(dict(ep=ep, s=s, lin=k == K144, olin=(ok == K144) if ok else None, won=won, sc=sc, mn=mn, day=m['day'].group(2), bank=float(m['bank'].group(2)), obank=float(m['opp_bank'].group(2))))
print('席位 %d, 血统 %d(%.1f%%), 日期 %s ~ %s' % (len(recs), sum(r['lin'] for r in recs), 100.0 * sum(r['lin'] for r in recs) / max(1, len(recs)), min(r['day'] for r in recs), max(r['day'] for r in recs)))
bands = [(2900, 9999), (2700, 2900), (2500, 2700), (2300, 2500), (2000, 2300), (0, 2000)]
wr = lambda v: ('%3.0f%% (%d)' % (100.0 * sum(x['won'] for x in v) / len(v), len(v))) if v else '   -'
print('%-9s %5s %5s %5s | %10s %11s %12s | %8s %8s' % ('局均分段', '席位', '血统', '占比', '血统胜率', '血统vs血统', '血统vs非血统', '血统均钱', '非血统均钱'))
for lo, hi in bands:
    b = [x for x in recs if lo <= x['sc'] < hi]; L = [x for x in b if x['lin']]; N = [x for x in b if not x['lin']]
    print('%-9s %5d %5d %4.0f%% | %10s %11s %12s | %8.0f %8.0f' % ('%d-%d' % (lo, hi), len(b), len(L), 100.0 * len(L) / max(1, len(b)), wr(L), wr([x for x in L if x['olin'] is True]), wr([x for x in L if x['olin'] is False]),
          sum(x['bank'] for x in L) / max(1, len(L)), sum(x['bank'] for x in N) / max(1, len(N))))
# 非血统在高段对血统的胜率(= 反应式/其他血统能否压制主干)
for lo, hi in bands[:3]:
    N = [x for x in recs if lo <= x['sc'] < hi and not x['lin'] and x['olin'] is True]
    print('非血统 vs 血统 %d-%d: %s' % (lo, hi, wr(N)))
