# -*- coding: utf-8 -*-
# 终局最后 8 步(712-719)与 d27-29 的双方钱变化 + 卖单明细对照(回放)。用法: python intent/terminal_diff.py <replay.json> ...
import sys, json, glob, os, collections
def money(st, seat, t):
    s = st[min(t, len(st) - 1)][seat]; return s['observation']['farms'][seat]['money'] if s.get('observation') else 0
for rp in sys.argv[1:]:
    j = json.load(open(rp)); st = j['steps']; ep = os.path.basename(rp)[:-5]
    pf = glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s_s*.json' % ep)
    op = int(json.load(open(pf[0]))['seat']); my = 1 - op
    print('== %s 我=%d' % (ep, my))
    for lab, seat in (('我', my), ('对', op)):
        segs = [(648, 672), (672, 696), (696, 712), (712, 719)]
        parts = ['%d-%d %+6.0f' % (a, b, money(st, seat, b) - money(st, seat, a)) for a, b in segs]
        sells = collections.Counter(); dumps = collections.Counter()
        for t in range(696, 719):
            a = (st[t + 1][seat].get('action') if t + 1 < len(st) else None) or {}
            for m in (a.get('market') or []):
                if m and len(m) > 2 and m[0] == 'SELL':
                    if int(m[2]) >= 500: dumps[m[1]] += 1
                    else: sells[m[1]] += int(m[2])
        sh = st[712][seat]['observation']['private']['shed'] if st[712][seat].get('observation') else {}
        print('  %s Δ钱 %s | 696-718 卖(件) %s | dump单 %s | step712 仓 %s' % (lab, ' '.join(parts), dict(sells), dict(dumps), {k: v for k, v in (sh or {}).items() if v and k not in ('COW', 'SHEEP', 'GOOSE')}))
