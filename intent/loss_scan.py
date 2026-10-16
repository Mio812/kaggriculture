# -*- coding: utf-8 -*-
# 负局批量扫描:每局 店序(前 4)/对手番茄卖量(d26-29)/对手 d18 多种格数/对手 d26-29 多收割数/分阶段钱差(d0-17, d18-25, d26-29)/对手 dump 单数。用法: python intent/loss_scan.py <replay.json> ...
import sys, json, glob, os, collections
def money(st, seat, t):
    s = st[min(t, len(st) - 1)][seat]; return s['observation']['farms'][seat]['money'] if s.get('observation') else 0
for rp in sys.argv[1:]:
    j = json.load(open(rp)); st = j['steps']; ep = os.path.basename(rp)[:-5]
    pf = glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s_s*.json' % ep)
    if not pf: continue
    op = int(json.load(open(pf[0]))['seat']); my = 1 - op
    shops = st[min(700, len(st) - 1)][my]['observation']['town']['unlocked_shops'][:4]
    def acts(seat, d, kind):
        n = 0
        for t in range(d * 24, min(719, d * 24 + 24)):
            a = (st[t + 1][seat].get('action') if t + 1 < len(st) else None) or {}
            for u in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
                if u and u[0] == kind: n += 1
        return n
    def sells(seat, d0, d1, item):
        q = 0; dumps = 0
        for t in range(d0 * 24, min(719, d1 * 24 + 24)):
            a = (st[t + 1][seat].get('action') if t + 1 < len(st) else None) or {}
            for m in (a.get('market') or []):
                if m and len(m) > 2 and m[0] == 'SELL':
                    if int(m[2]) >= 500: dumps += 1
                    elif m[1] == item: q += int(m[2])
        return q, dumps
    tom_o, dumps_o = sells(op, 24, 29, 'TOMATO'); tom_m, dumps_m = sells(my, 24, 29, 'TOMATO')
    plant18 = acts(op, 18, 'PLANT') - acts(my, 18, 'PLANT'); harv = sum(acts(op, d, 'HARVEST') - acts(my, d, 'HARVEST') for d in range(26, 30))
    gaps = [(money(st, my, t1) - money(st, op, t1)) - (money(st, my, t0) - money(st, op, t0)) for t0, t1 in ((0, 432), (432, 624), (624, 719))]
    print('%s %-42s 对手番茄 d24-29 %3d(我 %3d) d18多种 %+3d d26-29多收 %+3d | 钱差变化 d0-17 %+7.0f d18-25 %+7.0f d26-29 %+7.0f | 对手dump %d 我dump %d | 终局 我 %.0f 对 %.0f' % (
        ep, '/'.join(s[:6] for s in shops), tom_o, tom_m, plant18, harv, gaps[0], gaps[1], gaps[2], dumps_o, dumps_m, st[-1][my]['reward'], st[-1][op]['reward']))
