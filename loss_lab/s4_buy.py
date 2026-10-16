# -*- coding: utf-8 -*-
"""S4: 采购/饲料台账 —— 把 total_spend 拆到「买产品(逐品)/种/畜/地/雇」, 并算逐品净盈亏。

买价 = 先扣库存再计价(FOUNDATION L59), 逐件走价。用 telemetry 的 total_spend 逐小时差分做验收:
  某小时该席只有一条 BUY_PRODUCT、且另一席同一步没买同品 ⇒ 建模成本必须与差分逐分钱相符, 否则记为 AMBIG。
"""
import json
import os
import pickle
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim  # noqa: E402

EPS = ['105870797', '105828238', '105827275', '105820809']
CACHE = '/mnt/d/kaggle/kaggriculture/loss_lab/cache'


def buy_cost(item, inv, q):
    c = 0.0
    I = float(inv)
    for _ in range(q):
        I -= 1
        c += core.price(item, I)
    return c


def run(ep):
    R = core.load(ep)
    g = kagsim.Game(R['seed'])
    prev = [g.telemetry(0), g.telemetry(1)]
    shed0 = [dict(g.observe(s)['private']['shed']) for s in (0, 1)]
    buy_units = [Counter(), Counter()]
    buy_cost_c = [Counter(), Counter()]
    fixed = [Counter(), Counter()]
    ambig = [0.0, 0.0]
    ambig_n = [0, 0]
    hire = [0.0, 0.0]
    daily_buy = [defaultdict(Counter), defaultdict(Counter)]
    for t in range(core.STEPS):
        o = g.observe(0)
        inv = dict(o['market']['inventory'])
        day = o['day']
        acts = [R['a'][0][t], R['a'][1][t]]
        orders = [[], []]
        for s in (0, 1):
            if isinstance(acts[s], dict):
                orders[s] = [x for x in (acts[s].get('market') or [])[:10] if x]
        g.step(acts[0], acts[1])
        cur = [g.telemetry(0), g.telemetry(1)]
        for s in (0, 1):
            ds = cur[s]['total_spend'] - prev[s]['total_spend']
            dh = cur[s]['hire_paid'] - prev[s]['hire_paid']
            hire[s] += dh
            rest = ds - dh
            if abs(rest) < 1e-9:
                continue
            bp = [x for x in orders[s] if x[0] == 'BUY_PRODUCT']
            bs = [x for x in orders[s] if x[0] == 'BUY_SEED']
            ba = [x for x in orders[s] if x[0] == 'BUY_ANIMAL']
            bl = [x for x in orders[s] if x[0] == 'BUY_LAND']
            # 只有一条 BUY_PRODUCT 且无其它买单, 且对手同步没买同品 -> 可解
            oth_same = any(x[0] == 'BUY_PRODUCT' and x[1] == bp[0][1] for x in orders[1 - s]) if bp else False
            if len(bp) == 1 and not bs and not ba and not bl and not oth_same:
                it = bp[0][1]
                q = int(bp[0][2]) if len(bp[0]) > 2 else 1
                # 部分成交: 找出实际件数
                got = None
                for k in range(q, -1, -1):
                    if abs(buy_cost(it, inv[it], k) - rest) < 0.51:
                        got = k
                        break
                if got is not None:
                    buy_units[s][it] += got
                    buy_cost_c[s][it] += rest
                    daily_buy[s][day][it] += got
                    continue
            if not bp and (bs or ba or bl) :
                # 固定价类, 直接按订单摊(可能被部分拒绝, 用 rest 校准)
                sc = sum(core.SEED_COST.get(x[1], 50) * (int(x[2]) if len(x) > 2 else 1) for x in bs)
                ac = sum(core.ANIMAL_COST.get(x[1], 400) * (int(x[2]) if len(x) > 2 else 1) for x in ba)
                if bl and not bs and not ba:
                    fixed[s]['LAND'] += rest
                    continue
                if sc and not ac and not bl:
                    fixed[s]['SEED'] += rest
                    continue
                if ac and not sc and not bl:
                    fixed[s]['ANIMAL'] += rest
                    continue
            ambig[s] += rest
            ambig_n[s] += 1
        prev = cur
    tel = [g.telemetry(0), g.telemetry(1)]
    shedF = [dict(g.observe(s)['private']['shed']) for s in (0, 1)]
    return dict(R=R, tel=tel, buy_units=buy_units, buy_cost=buy_cost_c, fixed=fixed,
                ambig=ambig, ambig_n=ambig_n, hire=hire, shed0=shed0, shedF=shedF,
                daily_buy=daily_buy, money=[float(g.observe(0)['farms'][s]['money']) for s in (0, 1)])


def main():
    for ep in EPS:
        D = run(ep)
        R = D['R']
        me, op = R['me'], R['op']
        L = {me: 'OURS', op: 'THEM'}
        with open(os.path.join(CACHE, '%s.pkl' % ep), 'rb') as f:
            P = pickle.load(f)
        import s2_econ
        A = s2_econ.analyse(ep)
        print('=' * 112)
        print('EP %s | OURS $%.0f | THEM "%s" $%.0f | delta %+.0f' % (
            ep, D['money'][me], R['names'][op], D['money'][op], D['money'][me] - D['money'][op]))
        for s in (me, op):
            t = D['tel'][s]
            acct = ['HIRE $%.0f' % D['hire'][s]]
            acct += ['%s $%.0f' % (k, v) for k, v in D['fixed'][s].most_common()]
            acct += ['BUY_%s %du $%.0f' % (k, D['buy_units'][s][k], v) for k, v in D['buy_cost'][s].most_common()]
            acct += ['AMBIG $%.0f(%dh)' % (D['ambig'][s], D['ambig_n'][s])]
            got = D['hire'][s] + sum(D['fixed'][s].values()) + sum(D['buy_cost'][s].values()) + D['ambig'][s]
            print('  %-5s spend $%.0f (accounted $%.0f) = %s' % (L[s], t['total_spend'], got, '  '.join(acct)))
        print('  -- 逐品净盈亏 (售入 - 采购) 与饲料流 --')
        print('  %-11s | %-34s | %-34s | %s' % ('item', 'OURS prod/buy/sold/fed | 净$', 'THEM prod/buy/sold/fed | 净$', 'net delta'))
        for it in core.ITEMS:
            row = []
            nets = {}
            for s in (me, op):
                prod = A['prod_item'][s][it]
                buy = D['buy_units'][s][it]
                sold = A['units_item'][s][it]
                disc = A['disc_item'][s][it]
                dshed = D['shedF'][s].get(it, 0) - D['shed0'][s].get(it, 0)
                fed = prod + buy - sold - disc - dshed
                net = A['rev_item'][s][it] - D['buy_cost'][s][it]
                nets[s] = net
                row.append('%4d/%4d/%4d/%4d | %+8.0f' % (prod, buy, sold, fed, net))
            if all(x.startswith('   0/   0/   0/   0') for x in row):
                continue
            print('  %-11s | %-34s | %-34s | %+9.0f' % (it, row[0], row[1], nets[me] - nets[op]))
        for s in (me, op):
            print('  %-5s 局末仓存: %s' % (L[s], {k: v for k, v in D['shedF'][s].items() if v}))
        # 逐日买入(前 12 天)
        print('  -- 逐日采购件数 (OURS / THEM) --')
        for d in range(30):
            a = dict(D['daily_buy'][me][d])
            b = dict(D['daily_buy'][op][d])
            if a or b:
                print('    d%-2d  %-40s | %s' % (d, a, b))
        print()


if __name__ == '__main__':
    main()
