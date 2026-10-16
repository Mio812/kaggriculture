# -*- coding: utf-8 -*-
# 混合对手 book(0920):把两张同条目的表(对 thomas 建 / 对 V50 建)按候选合并 —— 每个候选的分 = 两对手全部采样未来差额的平均(对人群混合的最优反应, 不需要线上识别血统),
#   并报 三种选法(thomas 表 / V50 表 / 混合)两两一致率。
#   用法: A=analysis/book_thomas B=analysis/book_v50 F=2 TOPN=4 OUT=index/book_mix.json python intent/book_mix.py
import os, json, glob
A = os.environ.get('A', '/mnt/d/kaggle/data/analysis/book_thomas'); B = os.environ.get('B', '/mnt/d/kaggle/data/analysis/book_ahmed50'); F = int(os.environ.get('F', '2')); TOPN = int(os.environ.get('TOPN', '4'))
OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/index/book_mix.json'); STEP = int(os.environ.get('STEP', '216'))


def load(wd):
    out = {}
    for tf in glob.glob(wd + '/*_trace.json'):
        tr = json.load(open(tf)); rids = ([tr['chosen']] if tr['chosen'] is not None else []) + [x for x in tr['order'] if x != tr['chosen']][:TOPN]; sc = {}
        for rid in rids:
            ms = [json.load(open(f))['margin'] for f in ['%s/%s_f%d_%d.json' % (wd, tr['eid'].replace('|', '_'), k, rid) for k in range(F)] if os.path.exists(f)]
            if ms: sc[rid] = ms
        if tr.get('key') and len(sc) >= 2: out['%s|%s' % (tr['eid'], tr['key'])] = {'sc': sc, 'chosen': tr['chosen'], 'known': tr['known']}
    return out


a, b = load(A), load(B); keys = sorted(set(a) | set(b)); ent = {}; agree_ab = agree_am = agree_bm = both = 0
for k in keys:
    sa = a.get(k, {}).get('sc', {}); sb = b.get(k, {}).get('sc', {}); rids = set(sa) | set(sb)
    mix = {r: (sum(sa.get(r, [])) + sum(sb.get(r, []))) / (len(sa.get(r, [])) + len(sb.get(r, []))) for r in rids}
    chosen = (a.get(k) or b.get(k))['chosen']; best = max(mix, key=lambda r: (mix[r], r == chosen))
    ent[k] = {'rid': best, 'mean': mix[best], 'chosen': chosen, 'chosen_mean': mix.get(chosen), 'cands': {str(r): v for r, v in mix.items()}, 'known': (a.get(k) or b.get(k))['known'], 'src': ('A' if k in a else '') + ('B' if k in b else '')}
    if k in a and k in b:
        both += 1; ba = max(sa, key=lambda r: (sum(sa[r]) / len(sa[r]), r == chosen)); bb = max(sb, key=lambda r: (sum(sb[r]) / len(sb[r]), r == chosen))
        agree_ab += ba == bb; agree_am += ba == best; agree_bm += bb == best
json.dump({'step': STEP, 'nk': STEP // 72, 'opp': 'mix', 'F': F, 'entries': ent}, open(OUT, 'w'), indent=0)
print('混合表 %s: %d 条目(两表都有 %d);一致率 thomas表=V50表 %.0f%%, thomas表=混合 %.0f%%, V50表=混合 %.0f%%;换选 %d' % (OUT, len(ent), both, 100 * agree_ab / max(1, both), 100 * agree_am / max(1, both), 100 * agree_bm / max(1, both), sum(1 for v in ent.values() if v['rid'] != v['chosen'])))
