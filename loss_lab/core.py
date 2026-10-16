# -*- coding: utf-8 -*-
"""core.py - 输局解剖公用件。只读回放, 用 kagsim 位精确重放, 逐小时 telemetry 差分。

口径(与 tape_lab/tape_build.py 一致):
  steps[t]['observation'] 是 steps[t]['action'] 之后的状态; tape[i] == steps[i+1].action
  ⇒ 动作流 = [steps[t][seat]['action'] for t in 1..719]  (719 条)
"""
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim  # noqa: E402

STEPS = 719
OUR_TEAMS = ('MioValentine',)
LIVE = '/mnt/d/kaggle/data/live_gold'
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'MELON': 80, 'STRAWBERRY': 100}
ANIMAL_COST = {'COW': 400, 'SHEEP': 500, 'GOOSE': 300}
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}

# 市场价格参数(与 tools/revenue_decomp.py 一致, 引擎表)
MKT = {
    'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70),
    'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60), 'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60),
    'MELON': (250, 300, 'log', 0.20, 'sq', 3.60), 'EGG': (50, 332, 'hinge', 0.40, 'log', 0.20),
    'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60), 'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20),
    'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40),
}
I0 = 10000


def _shape(f, x, T=None):
    x = max(0.0, x)
    if f == 'linear':
        return x
    if f == 'sq':
        return x * x
    if f == 'sqrt':
        return math.sqrt(x)
    if f == 'log':
        return math.log(1.0 + x)
    if f == 'hinge':
        if not T or T <= 0:
            return x
        u = x / T
        return u + 8.0 * max(0.0, u - 1.0) ** 2
    return x


def price(item, inv):
    """卖价 = 卖前库存报价, 四舍五入到整数美元, 地板 $1。

    ⚠️ 0906 标定: 引擎是 round 不是 truncate(肥 inv=10016 -> 96.8 -> $97, obs 逐格相符);
    卖单逐件走价(12 麦从 inv=9966 起 = 4x31+8x30 = 364, 与 telemetry 精确相符)。
    """
    b, T, bf, bt, af, at = MKT[item]
    if inv >= I0:
        v = b - at * b / _shape(af, T, T) * _shape(af, inv - I0, T)
    else:
        v = b + bt * b / _shape(bf, T, T) * _shape(bf, I0 - inv, T)
    return max(1.0, float(math.floor(max(1.0, v) + 0.5)))


def buy_price(item, inv):
    """买价 = 先扣库存再计价(FOUNDATION L59: 每单位先对买方不利移动一步)。"""
    return price(item, inv - 1)


def h100_of(tape):
    return hashlib.sha1(json.dumps(tape[:100], sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def load(ep):
    fp = os.path.join(LIVE, '%s.json' % ep)
    with open(fp) as f:
        rep = json.load(f)
    info = rep.get('info') or {}
    names = info.get('TeamNames') or []
    me = next((i for i, n in enumerate(names) if str(n) in OUR_TEAMS), None)
    assert me is not None, 'our seat not found: %r' % (names,)
    steps = rep['steps']
    assert len(steps) == STEPS + 1, 'steps=%d' % len(steps)
    a = [[steps[t][s].get('action') for t in range(1, STEPS + 1)] for s in (0, 1)]
    return {'ep': str(ep), 'rep': rep, 'seed': int(info['seed']), 'names': names,
            'me': me, 'op': 1 - me, 'a': a, 'rewards': rep.get('rewards'),
            'statuses': rep.get('statuses')}


def _dd(cur, prev, key):
    c, p = cur[key], prev[key]
    if isinstance(c, dict):
        return {k: c[k] - p.get(k, 0) for k in c if c[k] - p.get(k, 0)}
    return c - p


def replay(R, hourly=True):
    """位精确重放。返回 {'money':[m0,m1], 'exact':bool, 'H':[逐步记录]}"""
    g = kagsim.Game(R['seed'])
    H = []
    prev = [g.telemetry(0), g.telemetry(1)]
    for t in range(STEPS):
        o = g.observe(0)
        rec = None
        if hourly:
            mk = o['market']
            rec = {'t': t, 'day': o['day'], 'hour': o['hour'],
                   'inv': dict(mk['inventory']), 'px': dict(mk['prices']),
                   'money': [float(o['farms'][s]['money']) for s in (0, 1)],
                   'shops': list((o.get('town') or {}).get('unlocked_shops') or []),
                   'pos': [[tuple(o['farms'][s]['farmer'])] + [tuple(x) for x in o['farms'][s]['hands']] for s in (0, 1)],
                   'nhands': [len(o['farms'][s]['hands']) for s in (0, 1)],
                   'quads': [list(o['farms'][s]['unlocked_quadrants']) for s in (0, 1)]}
            if o['hour'] == 12 or o['hour'] == 0:
                rec['tiles'] = [o['farms'][s]['tiles'] for s in (0, 1)]
        g.step(R['a'][0][t], R['a'][1][t])
        if hourly:
            cur = [g.telemetry(0), g.telemetry(1)]
            rec['d'] = [{k: _dd(cur[s], prev[s], k) for k in
                         ('produced_by_item', 'sold_by_item', 'discarded_by_item', 'sell_revenue',
                          'total_spend', 'hire_paid', 'sold_units', 'shed_discarded_units',
                          'sell_dead_units', 'refused_buy_animal', 'refused_buy_land',
                          'refused_buy_product', 'refused_buy_seed', 'refused_hire')}
                        for s in (0, 1)]
            prev = cur
            H.append(rec)
    of = g.observe(0)['farms']
    m = [float(of[0]['money']), float(of[1]['money'])]
    rec_rw = [float(x) for x in (R['rewards'] or [None, None])]
    exact = all(abs(m[i] - rec_rw[i]) < 1e-6 for i in (0, 1))
    tel = [g.telemetry(0), g.telemetry(1)]
    ofin = g.observe(0)
    return {'money': m, 'exact': exact, 'H': H, 'tel': tel, 'final_obs': ofin}
