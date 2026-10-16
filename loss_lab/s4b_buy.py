# -*- coding: utf-8 -*-
"""S4b: 采购台账(求解式)。每小时用「精确 spend 差分」当方程, 在(种/畜/地/产品)的成交件数上搜解。

价格: 种/畜/地 = 固定价; 产品买价 = 先扣库存再计价, 逐件走价。
两席同步买同品时另试三种交错(我先 / 他先 / 逐件并行), 取能对上差分的那个。
解不出来的小时列为 AMBIG 并打印, 保证账面可审。
"""
import itertools
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim  # noqa: E402

EPS = ['105870797', '105828238', '105827275', '105820809']
LAND = [0, 1000, 2000, 4000, 8000]   # 待标定


def bcost(item, inv, q, skip=0):
    """从库存 inv 起买 q 件的花费; skip = 对手在我之前先扣掉的件数。"""
    c = 0.0
    I = float(inv) - skip
    for _ in range(q):
        I -= 1
        c += core.price(item, I)
    return c


def solve_hour(rest, inv, orders, opp_orders, land_paid):
    """返回 (dict 分类, ok)。 rest = 该小时非雇工的精确支出。"""
    seeds = [(x[1], int(x[2]) if len(x) > 2 else 1) for x in orders if x[0] == 'BUY_SEED']
    anims = [(x[1], int(x[2]) if len(x) > 2 else 1) for x in orders if x[0] == 'BUY_ANIMAL']
    prods = [(x[1], int(x[2]) if len(x) > 2 else 1) for x in orders if x[0] == 'BUY_PRODUCT']
    lands = [x for x in orders if x[0] == 'BUY_LAND']
    if len(prods) > 2:
        return None, False
    opp_same = {}
    for it, q in prods:
        opp_same[it] = sum((int(x[2]) if len(x) > 2 else 1) for x in opp_orders
                           if x[0] == 'BUY_PRODUCT' and x[1] == it)
    # 枚举固定价部分的成交件数
    sranges = [range(q, -1, -1) for _, q in seeds]
    aranges = [range(q, -1, -1) for _, q in anims]
    lopts = [0]
    if lands:
        lopts = [0] + [LAND[i] for i in range(1, len(LAND))]
    pranges = [range(q, -1, -1) for _, q in prods]
    skips = [0]
    for it, q in prods:
        if opp_same.get(it):
            skips = [0, opp_same[it]]
            break
    for sv in itertools.product(*sranges) if sranges else [()]:
        sc = sum(core.SEED_COST.get(seeds[i][0], 50) * sv[i] for i in range(len(seeds)))
        if sc > rest + 0.5:
            continue
        for av in itertools.product(*aranges) if aranges else [()]:
            ac = sum(core.ANIMAL_COST.get(anims[i][0], 400) * av[i] for i in range(len(anims)))
            if sc + ac > rest + 0.5:
                continue
            for lc in lopts:
                base = sc + ac + lc
                if base > rest + 0.5:
                    continue
                if not prods:
                    if abs(base - rest) < 0.5:
                        out = Counter()
                        for i, (it, _q) in enumerate(seeds):
                            out['SEED'] += core.SEED_COST.get(it, 50) * sv[i]
                        for i, (it, _q) in enumerate(anims):
                            out['ANIMAL'] += core.ANIMAL_COST.get(it, 400) * av[i]
                        if lc:
                            out['LAND'] += lc
                        return (out, Counter()), True
                    continue
                for sk in skips:
                    for pv in itertools.product(*pranges):
                        pc = 0.0
                        I = dict(inv)
                        ok2 = True
                        for i, (it, _q) in enumerate(prods):
                            pc += bcost(it, I[it], pv[i], sk if opp_same.get(it) else 0)
                            I[it] -= pv[i]
                            if pc > rest - base + 0.5:
                                ok2 = False
                                break
                        if not ok2:
                            continue
                        if abs(base + pc - rest) < 0.5:
                            out = Counter()
                            units = Counter()
                            for i, (it, _q) in enumerate(seeds):
                                out['SEED'] += core.SEED_COST.get(it, 50) * sv[i]
                            for i, (it, _q) in enumerate(anims):
                                out['ANIMAL'] += core.ANIMAL_COST.get(it, 400) * av[i]
                            if lc:
                                out['LAND'] += lc
                            I = dict(inv)
                            for i, (it, _q) in enumerate(prods):
                                c = bcost(it, I[it], pv[i], sk if opp_same.get(it) else 0)
                                out['BUY_' + it] += c
                                units[it] += pv[i]
                                I[it] -= pv[i]
                            return (out, units), True
    return None, False


def run(ep):
    R = core.load(ep)
    g = kagsim.Game(R['seed'])
    prev = [g.telemetry(0), g.telemetry(1)]
    shed0 = [dict(g.observe(s)['private']['shed']) for s in (0, 1)]
    cat = [Counter(), Counter()]
    units = [Counter(), Counter()]
    daily = [defaultdict(Counter), defaultdict(Counter)]
    amb = [[], []]
    land_paid = [0, 0]
    for t in range(core.STEPS):
        o = g.observe(0)
        inv = dict(o['market']['inventory'])
        day = o['day']
        acts = [R['a'][0][t], R['a'][1][t]]
        orders = [[x for x in ((acts[s] or {}).get('market') or [])[:10] if x] if isinstance(acts[s], dict) else []
                  for s in (0, 1)]
        g.step(acts[0], acts[1])
        cur = [g.telemetry(0), g.telemetry(1)]
        for s in (0, 1):
            ds = cur[s]['total_spend'] - prev[s]['total_spend']
            dh = cur[s]['hire_paid'] - prev[s]['hire_paid']
            cat[s]['HIRE'] += dh
            rest = ds - dh
            if abs(rest) < 1e-9:
                continue
            r, ok = solve_hour(rest, inv, orders[s], orders[1 - s], land_paid[s])
            if ok:
                cat[s].update(r[0])
                units[s].update(r[1])
                for it, q in r[1].items():
                    daily[s][day][it] += q
            else:
                cat[s]['AMBIG'] += rest
                amb[s].append((t, day, rest, orders[s]))
        prev = cur
    tel = [g.telemetry(0), g.telemetry(1)]
    shedF = [dict(g.observe(s)['private']['shed']) for s in (0, 1)]
    return dict(R=R, tel=tel, cat=cat, units=units, daily=daily, amb=amb,
                shed0=shed0, shedF=shedF,
                money=[float(g.observe(0)['farms'][s]['money']) for s in (0, 1)])


if __name__ == '__main__':
    import pickle
    import s2_econ
    OUT = {}
    for ep in EPS:
        D = run(ep)
        R = D['R']
        me, op = R['me'], R['op']
        L = {me: 'OURS', op: 'THEM'}
        A = s2_econ.analyse(ep)
        print('=' * 112)
        print('EP %s | OURS $%.0f | THEM "%s" $%.0f | delta %+.0f' % (
            ep, D['money'][me], R['names'][op], D['money'][op], D['money'][me] - D['money'][op]))
        for s in (me, op):
            print('  %-5s spend $%.0f = %s' % (
                L[s], D['tel'][s]['total_spend'],
                '  '.join('%s $%.0f%s' % (k, v, (' (%du)' % D['units'][s][k[4:]]) if k.startswith('BUY_') else '')
                          for k, v in D['cat'][s].most_common())))
            if D['amb'][s]:
                print('        AMBIG hours: %s' % [(x[0], round(x[2])) for x in D['amb'][s][:8]])
        print('  -- 逐品: 产/买/卖/自用 | 售入$ / 采购$ / 净$ --')
        print('  %-11s | %-40s | %-40s | %s' % ('item', 'OURS', 'THEM', 'net delta'))
        for it in core.ITEMS:
            cells = []
            nets = {}
            for s in (me, op):
                prod = A['prod_item'][s][it]
                buy = D['units'][s][it]
                sold = A['units_item'][s][it]
                disc = A['disc_item'][s][it]
                dshed = D['shedF'][s].get(it, 0) - D['shed0'][s].get(it, 0)
                fed = prod + buy - sold - disc - dshed
                rev = A['rev_item'][s][it]
                cost = D['cat'][s]['BUY_' + it]
                nets[s] = rev - cost
                cells.append('%4d/%4d/%4d/%4d  %7.0f/%7.0f/%+8.0f' % (prod, buy, sold, fed, rev, cost, rev - cost))
            if cells[0].startswith('   0/   0/   0/   0') and cells[1].startswith('   0/   0/   0/   0'):
                continue
            print('  %-11s | %-40s | %-40s | %+9.0f' % (it, cells[0], cells[1], nets[me] - nets[op]))
        print('  -- 逐日采购件数 --')
        for d in range(30):
            a = dict(D['daily'][me][d])
            b = dict(D['daily'][op][d])
            if a or b:
                print('    d%-2d  %-38s | %s' % (d, a, b))
        OUT[ep] = {'cat': D['cat'], 'units': D['units'], 'me': me, 'op': op}
        print()
    with open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/s4b.pkl', 'wb') as f:
        pickle.dump(OUT, f, protocol=4)
