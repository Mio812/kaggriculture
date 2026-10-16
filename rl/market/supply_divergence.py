# -*- coding: utf-8 -*-
# 供给曲线分叉(0923, USER 审计:「录带只在 ~d8 前忠实, 而 DP 的价值在 d16+」):
#   对每一局真实对手带, 用 d9 净供给签名在活体带库里匹配一条「我们线上能拿到的」带(排除本局自身),
#   逐品类画【逐日累计供给】真实 vs 匹配 的差 ⇒ 这个差就是步骤 2 衰减的来源, 也给出衰减的上界(不用跑 DP)。
#   用法: POOL=analysis/panel_v56_h17 LIB=index/live_opp_lib_v4.json [N=40] python intent/supply_divergence.py
import os, sys, json, glob, zlib, base64, collections, statistics as st
AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
POOL = os.environ.get('POOL', AN + '/panel_v56_h17'); LIB = os.environ.get('LIB', IDX + '/live_opp_lib_v4.json'); N = int(os.environ.get('N', '40'))
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
KEYDAYS = [6, 9, 12, 16, 20, 24, 29]


def sells_by_day(tape):
    """录带 → {item: {day: 累计卖出件数}}"""
    cum = {it: collections.defaultdict(int) for it in ITEMS}; run = {it: 0 for it in ITEMS}
    for t, a in enumerate(tape):
        for o in ((a or {}).get('market') or []):
            if o and o[0] == 'SELL' and len(o) > 2 and o[1] in run: run[o[1]] += int(o[2])
        if t % 24 == 23:
            d = t // 24
            for it in ITEMS: cum[it][d] = run[it]
    for it in ITEMS: cum[it][29] = run[it]
    return cum


L = json.load(open(LIB)); FROM = int(L.get('from', 0) or 0)
def lib_tape(i):
    return [None] * FROM + json.loads(zlib.decompress(base64.b64decode(L['tapes'][i]['z'])).decode('utf-8'))


rows = []; matched = 0; nomatch = 0
files = sorted(glob.glob(POOL + '/*.json'))[:N]
for f in files:
    r = json.load(open(f)); seat = int(r['seat']); shops = r['shops']; true_tape = r['tape']
    key3 = '%s|%s|%s|%d' % (shops[0], shops[1], shops[2], seat); key2 = '%s|%s|%d' % (shops[0], shops[1], seat)
    idxs = list(L['index'].get(key3) or []) or list(L['index'].get(key2) or [])
    idxs = [i for i in idxs if L['tapes'][i]['seed'] != r['seed']]
    if not idxs: nomatch += 1; continue
    tru = sells_by_day(true_tape)
    sig_t = {it: tru[it][9] for it in ITEMS}                                   # d9 累计卖出 ≈ 净供给签名的可观测代理
    best = min(idxs, key=lambda i: sum(abs(sells_by_day(lib_tape(i))[it][9] - sig_t[it]) for it in ITEMS))
    mt = sells_by_day(lib_tape(best)); matched += 1
    for d in KEYDAYS:
        for it in ITEMS:
            a, b = tru[it][d], mt[it][d]
            if a or b: rows.append({'day': d, 'item': it, 'true': a, 'match': b, 'absdiff': abs(a - b), 'rel': abs(a - b) / max(1, a)})
print('局 %d(匹配 %d, 无候选 %d), 库 %d 条' % (len(files), matched, nomatch, len(L['tapes'])))
print('  %-4s %8s %8s %8s %8s' % ('日', '真实均', '匹配均', '绝对差均', '相对差中位'))
for d in KEYDAYS:
    sub = [x for x in rows if x['day'] == d]
    if not sub: continue
    print('  d%-3d %8.0f %8.0f %8.0f %7.0f%%' % (d, st.mean(x['true'] for x in sub), st.mean(x['match'] for x in sub), st.mean(x['absdiff'] for x in sub), 100 * st.median(x['rel'] for x in sub)))
print('  按品类(d16 相对差中位):', ' | '.join('%s %.0f%%' % (it, 100 * st.median([x['rel'] for x in rows if x['day'] == 16 and x['item'] == it] or [0])) for it in ITEMS))
