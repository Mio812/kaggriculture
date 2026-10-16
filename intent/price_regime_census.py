# -*- coding: utf-8 -*-
# 0914 价格体制普查(架构诊断):对有完整观测的回放(我方天梯局), 逐局算
#   ① 死品倾销:各席按 ≤$5 价格卖出的件数与占比(生产了却白送);
#   ② 饥饿品机会:各品最高价 / 基价 ≥3× 的天数, 与两席在高价期(≥2× 基价)各卖了多少件、卖了多少钱;
#   ③ 两席终局钱与胜负 ⇒ 「看价格生产」的奖金规模。
#   用法: python intent/price_regime_census.py <replay.json glob>...
import sys, json, glob, collections
BASE = {'CARROT': 35, 'EGG': 50, 'FERTILIZER': 100, 'MELON': 250, 'MILK': 160, 'STRAWBERRY': 120, 'TOMATO': 60, 'WHEAT': 25, 'WOOL': 200}
files = []
for a in sys.argv[1:]: files += sorted(glob.glob(a))
tot = collections.Counter(); games = 0
print('%-9s %-3s %-4s | 我 死品件/总(%%) 高价卖$ | 对 死品件/总(%%) 高价卖$ | 饥饿品(最高价, ≥3×天数) | 我钱:对钱' % ('ep', '席', '结果'))
for fn in files:
    j = json.load(open(fn))
    if isinstance(j, list): continue
    st = j['steps']; names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    # 逐步价格(观测 = 该步动作前的市场)
    prices = [st[t][0]['observation']['market']['prices'] for t in range(720)]
    sold = {0: collections.Counter(), 1: collections.Counter()}; dead = {0: 0, 1: 0}; hi_rev = {0: 0.0, 1: 0.0}; hi_units = {0: collections.Counter(), 1: collections.Counter()}
    for t in range(719):
        for s in (0, 1):
            for m in ((st[t + 1][s].get('action') or {}).get('market') or []):
                if m and m[0] == 'SELL' and len(m) > 2 and int(m[2]) < 500:
                    it, n = m[1], int(m[2]); p = prices[t].get(it, 0)   # 报价近似:该步观测价
                    sold[s][it] += n
                    if p <= 5: dead[s] += n
                    if p >= 2 * BASE.get(it, 1e9): hi_rev[s] += p * n; hi_units[s][it] += n
    maxp = {it: max(prices[t].get(it, 0) for t in range(0, 720, 4)) for it in BASE}
    days3 = {it: sum(1 for d in range(30) if prices[24 * d].get(it, 0) >= 3 * BASE[it]) for it in BASE}
    starving = ['%s %d(%dd)' % (it[:4], maxp[it], days3[it]) for it in BASE if days3[it] >= 2]
    rw = [st[-1][s].get('reward') for s in (0, 1)]
    tm, to = sum(sold[my].values()), sum(sold[op].values())
    print('%-9s %-3d %-4s | %4d/%4d(%2.0f%%) %6.0f | %4d/%4d(%2.0f%%) %6.0f | %-40s | %.0f:%.0f' % (
        fn.split('/')[-1][:-5], my, '胜' if rw[my] > rw[op] else '负', dead[my], tm, 100.0 * dead[my] / max(1, tm), hi_rev[my], dead[op], to, 100.0 * dead[op] / max(1, to), hi_rev[op], ' '.join(starving)[:40], rw[my], rw[op]))
    games += 1; tot['dead_me'] += dead[my]; tot['dead_op'] += dead[op]; tot['hi_me'] += hi_rev[my]; tot['hi_op'] += hi_rev[op]; tot['starve_games'] += 1 if starving else 0
    tot['sold_me'] += tm; tot['sold_op'] += to
print('局数 %d | 我方死品 %d/%d (%.0f%%) 对手 %d/%d (%.0f%%) | 高价期卖$ 我均 %.0f 对手均 %.0f | 有饥饿品(≥3× 且 ≥2 天)的局 %d/%d' % (
    games, tot['dead_me'], tot['sold_me'], 100.0 * tot['dead_me'] / max(1, tot['sold_me']), tot['dead_op'], tot['sold_op'], 100.0 * tot['dead_op'] / max(1, tot['sold_op']), tot['hi_me'] / max(1, games), tot['hi_op'] / max(1, games), tot['starve_games'], games))
