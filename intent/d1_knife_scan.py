# -*- coding: utf-8 -*-
# 0914 d0/d1 现金刀锋扫描:我方天梯回放里, 我方与对手在 d0 h23 的钱、d1 h0 雇工是否被拒(d1 h1 单位数)、双方 step0/1 市场单, 与胜负。
#   用法: python intent/d1_knife_scan.py <replay.json>... (自动识别 Mio 席位)
import sys, json, glob
files = []
for a in sys.argv[1:]: files += sorted(glob.glob(a))
print('%-10s %-4s %-22s | %s | %s' % ('ep', '席', '结果', '我方 d0h23钱 d1h0钱 d1h1单位 d1h23单位 | 对手 同', 'step0 我方开局 | 对手开局'))
for fn in files:
    j = json.load(open(fn))
    if isinstance(j, list): continue
    st = j["steps"]; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    def money(s, t): return st[t][s]['observation']['farms'][s]['money']
    def units(s, t):
        o = st[t][s]['observation']; return len((o.get('private') or {}).get('inventories') or [])
    rw = [st[-1][s].get('reward') for s in (0, 1)]
    res = '%s %.0f:%.0f' % ('胜' if rw[my] > rw[op] else '负', rw[my], rw[op])
    m0 = (st[1][my].get('action') or {}).get('market'); o0 = (st[1][op].get('action') or {}).get('market')
    print('%-10s %-4d %-22s | 我 %5.0f %5.0f u%d u%d | 对 %5.0f %5.0f u%d u%d | %s | %s | %s' % (
        fn.split('/')[-1][:-5], my, res, money(my, 24), money(my, 25), units(my, 25), units(my, 47), money(op, 24), money(op, 25), units(op, 25), units(op, 47),
        json.dumps(m0), json.dumps(o0), str(names[op])[:18]))
