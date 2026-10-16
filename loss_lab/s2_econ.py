# -*- coding: utf-8 -*-
"""S2: 经济分解。逐小时 telemetry 差分(精确) + 逐品收入(价格曲线建模, 用精确总收入校验)。

逐品收入的取法:
  同一步里两席对同一品的卖单按「逐件并行」结算 —— 每一轮两边同时按当前库存报价, 然后库存 += 本轮成交件数。
  先在「本步只有一席卖、且只卖一品」的小时上标定, 再推广; 每小时的建模总收入必须与 telemetry 的
  sell_revenue 差分逐分钱相符, 不符的小时单列出来。
"""
import json
import os
import pickle
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

EPS = ['105870797', '105828238', '105827275', '105820809']
CACHE = '/mnt/d/kaggle/kaggriculture/loss_lab/cache'


def sell_orders(act):
    """返回 {item: units} —— 只看订单前 10 条(引擎 maxMarketOrdersPerTurn=10)。"""
    out = Counter()
    if not isinstance(act, dict):
        return out
    for o in (act.get('market') or [])[:10]:
        if not o or o[0] != 'SELL':
            continue
        try:
            q = int(o[2]) if len(o) > 2 else 1
        except Exception:
            q = 1
        out[o[1]] += q
    return out


def split_revenue(item, inv, qs):
    """逐件并行 lockstep: 返回 [rev_seat0, rev_seat1]。qs=[q0,q1] 是本步该品实际成交件数。"""
    rem = list(qs)
    rev = [0.0, 0.0]
    I = float(inv)
    while rem[0] > 0 or rem[1] > 0:
        p = core.price(item, I)
        n = 0
        for s in (0, 1):
            if rem[s] > 0:
                rev[s] += p
                rem[s] -= 1
                n += 1
        I += n
    return rev


def split_revenue_serial(item, inv, qs, first):
    """对照口径: 席 first 先整单走完, 再另一席。"""
    rev = [0.0, 0.0]
    I = float(inv)
    for s in (first, 1 - first):
        for _ in range(qs[s]):
            rev[s] += core.price(item, I)
            I += 1
    return rev


def analyse(ep):
    with open(os.path.join(CACHE, '%s.pkl' % ep), 'rb') as f:
        D = pickle.load(f)
    R, out = D['R'], D['out']
    H = out['H']
    me, op = R['me'], R['op']
    rev_item = [Counter(), Counter()]
    units_item = [Counter(), Counter()]
    prod_item = [Counter(), Counter()]
    disc_item = [Counter(), Counter()]
    rev_day = [Counter(), Counter()]
    units_day_item = [defaultdict(Counter), defaultdict(Counter)]
    bad = []
    modes = Counter()
    for rec in H:
        sold = [rec['d'][s]['sold_by_item'] for s in (0, 1)]
        exact_rev = [rec['d'][s]['sell_revenue'] for s in (0, 1)]
        for s in (0, 1):
            prod_item[s].update(rec['d'][s]['produced_by_item'])
            disc_item[s].update(rec['d'][s]['discarded_by_item'])
            units_item[s].update(sold[s])
            units_day_item[s][rec['day']].update(sold[s])
        allit = set(sold[0]) | set(sold[1])
        if not allit:
            if abs(exact_rev[0]) > 1e-6 or abs(exact_rev[1]) > 1e-6:
                bad.append((rec['t'], 'rev with no sold_by_item', exact_rev))
            continue
        mod = [0.0, 0.0]
        per = {}
        for it in allit:
            qs = [int(sold[0].get(it, 0)), int(sold[1].get(it, 0))]
            r = split_revenue(it, rec['inv'][it], qs)
            per[it] = r
            mod[0] += r[0]
            mod[1] += r[1]
        okp = all(abs(mod[s] - exact_rev[s]) < 0.5 for s in (0, 1))
        if not okp:
            # 试串行两个方向
            for first in (0, 1):
                m2 = [0.0, 0.0]
                p2 = {}
                for it in allit:
                    qs = [int(sold[0].get(it, 0)), int(sold[1].get(it, 0))]
                    r = split_revenue_serial(it, rec['inv'][it], qs, first)
                    p2[it] = r
                    m2[0] += r[0]
                    m2[1] += r[1]
                if all(abs(m2[s] - exact_rev[s]) < 0.5 for s in (0, 1)):
                    per, mod, okp = p2, m2, True
                    modes['serial%d' % first] += 1
                    break
        else:
            modes['lockstep'] += 1
        if not okp:
            modes['UNRESOLVED'] += 1
            bad.append((rec['t'], dict((k, [int(sold[0].get(k, 0)), int(sold[1].get(k, 0))]) for k in allit),
                        [round(exact_rev[0], 1), round(exact_rev[1], 1)], [round(mod[0], 1), round(mod[1], 1)]))
        for it, r in per.items():
            for s in (0, 1):
                rev_item[s][it] += r[s]
        for s in (0, 1):
            rev_day[s][rec['day']] += mod[s]
    return dict(R=R, out=out, me=me, op=op, rev_item=rev_item, units_item=units_item,
                prod_item=prod_item, disc_item=disc_item, rev_day=rev_day,
                units_day_item=units_day_item, bad=bad, modes=modes, H=H)


def report(A):
    R, out, me, op = A['R'], A['out'], A['me'], A['op']
    print('=' * 108)
    print('EP %s  seed %d   OURS=seat%d(%s) $%.0f   THEM=seat%d(%s) $%.0f   delta %+.0f' % (
        R['ep'], R['seed'], me, R['names'][me], out['money'][me], op, R['names'][op], out['money'][op],
        out['money'][me] - out['money'][op]))
    print('  revenue-attribution modes: %s   unresolved hours: %d' % (dict(A['modes']), len(A['bad'])))
    for b in A['bad'][:6]:
        print('    !! %s' % (b,))
    tot = [sum(A['rev_item'][s].values()) for s in (0, 1)]
    print('  modeled total revenue  seat0 $%.0f / seat1 $%.0f   (telemetry exact  $%.0f / $%.0f)' % (
        tot[0], tot[1], out['tel'][0]['sell_revenue'], out['tel'][1]['sell_revenue']))
    print()
    print('  %-12s | %28s | %28s | %s' % ('item', 'OURS  prod/sold/rev/avg$', 'THEM  prod/sold/rev/avg$', 'rev delta'))
    order = sorted(core.ITEMS, key=lambda i: -(A['rev_item'][me][i] + A['rev_item'][op][i]))
    for it in order:
        a = (A['prod_item'][me][it], A['units_item'][me][it], A['rev_item'][me][it])
        b = (A['prod_item'][op][it], A['units_item'][op][it], A['rev_item'][op][it])
        if not (a[0] or a[1] or b[0] or b[1]):
            continue
        print('  %-12s | %6d %6d $%8.0f %6.1f | %6d %6d $%8.0f %6.1f | %+9.0f' % (
            it, a[0], a[1], a[2], a[2] / max(1, a[1]), b[0], b[1], b[2], b[2] / max(1, b[1]), a[2] - b[2]))
    print('  %-12s | %6d %6d $%8.0f %6s | %6d %6d $%8.0f %6s | %+9.0f' % (
        'TOTAL', sum(A['prod_item'][me].values()), sum(A['units_item'][me].values()), tot[me], '',
        sum(A['prod_item'][op].values()), sum(A['units_item'][op].values()), tot[op], '', tot[me] - tot[op]))
    # 丢弃
    for lbl, s in (('OURS', me), ('THEM', op)):
        d = {k: v for k, v in A['disc_item'][s].items() if v}
        print('  %s discarded(腐烂/仓满): %s  shed_discarded_units=%d  sell_dead=%d' % (
            lbl, d or '{}', out['tel'][s]['shed_discarded_units'], out['tel'][s]['sell_dead_units']))
    # 支出分类(从订单推, 用 telemetry total_spend 校验)
    spend = [Counter(), Counter()]
    for t in range(core.STEPS):
        for s in (0, 1):
            act = R['a'][s][t]
            if not isinstance(act, dict):
                continue
            for o in (act.get('market') or [])[:10]:
                if not o:
                    continue
                try:
                    q = int(o[2]) if len(o) > 2 else 1
                except Exception:
                    q = 1
                if o[0] == 'BUY_SEED':
                    spend[s]['seed_ordered'] += core.SEED_COST.get(o[1], 50) * q
                elif o[0] == 'BUY_ANIMAL':
                    spend[s]['animal_ordered'] += core.ANIMAL_COST.get(o[1], 400) * q
                elif o[0] == 'BUY_PRODUCT':
                    spend[s]['product_ordered_units_' + o[1]] += q
                elif o[0] == 'BUY_LAND':
                    spend[s]['land_orders'] += 1
                elif o[0] == 'HIRE':
                    spend[s]['hire_orders'] += 1
    for lbl, s in (('OURS', me), ('THEM', op)):
        print('  %s spend total(exact) $%.0f = hire $%.0f + 其它 $%.0f | 下单口径: %s' % (
            lbl, out['tel'][s]['total_spend'], out['tel'][s]['hire_paid'],
            out['tel'][s]['total_spend'] - out['tel'][s]['hire_paid'],
            dict(spend[s].most_common())))
    return spend


if __name__ == '__main__':
    ALL = {}
    for ep in EPS:
        A = analyse(ep)
        report(A)
        ALL[ep] = A
    with open(os.path.join(CACHE, 's2.pkl'), 'wb') as f:
        pickle.dump({ep: {k: ALL[ep][k] for k in ('rev_item', 'units_item', 'prod_item', 'disc_item',
                                                  'rev_day', 'units_day_item', 'me', 'op')} for ep in ALL},
                    f, protocol=4)
