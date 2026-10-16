# -*- coding: utf-8 -*-
# 「它到底有多单线?」—— 把 plan() 每一步的输出记下来, 看它在不同对局之间到底变不变。
# 若跨对局几乎不变 => agent 是一条录好的计划, 局势判断能力 ≈ 0, 而且有明确的头部空间。
# 若变化很大 => 它已经在适应, 问题在别处。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:10]
KEYS = ['wheat_cap', 'straw_cap', 'melon_cap', 'tot_now', 'hands_top',
        'cut_straw', 'cut_melon', 'cut_wheat', 'tomato_n']

runs = []
for tp in TAPES:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    orig = a.plan
    log = {}
    def wrapped(ctx, state, _P, _V, _o=orig, _log=log):
        r = _o(ctx, state, _P, _V)
        d = ctx.get('day', None)
        if d is None: d = _log.get('_d', 0)
        _log.setdefault(d, []).append(tuple((r.get(k) if not isinstance(r.get(k), dict) else
                                             tuple(sorted(r[k].items()))) for k in KEYS)
                                      + (tuple(sorted(r['capw'].items())),))
        return r
    a.plan = wrapped
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        log['_d'] = step // 24
        g.step(a.agent(o0), b.agent(o1))
    runs.append({d: v for d, v in log.items() if isinstance(d, int)})

print('=' * 96)
print('每一天的计划向量, 在 %d 场【不同对局】之间有几种取值?' % len(runs))
print('=' * 96)
print('%3s | %10s %10s | %s' % ('日', '不同取值数', '最常见占比', '示例(众数)'))
tot_same = tot = 0
for d in range(29):
    vals = []
    for r in runs:
        v = r.get(d)
        if v: vals.append(v[-1])          # 取当天最后一次的计划
    if not vals: continue
    c = collections.Counter(vals)
    top, n = c.most_common(1)[0]
    tot_same += n; tot += len(vals)
    ex = dict(zip(KEYS, top[:len(KEYS)]))
    print('%3d | %10d %9.0f%% | wheat%s straw%s melon%s herd%s hands%s'
          % (d, len(c), 100.0 * n / len(vals), ex['wheat_cap'], ex['straw_cap'],
             ex['melon_cap'], ex['tot_now'], ex['hands_top']))
print()
print('=> 跨对局计划完全相同的比例: %.1f%% (%d/%d 个「日×对局」格)' % (100.0 * tot_same / tot, tot_same, tot))
print()
# 逐维: 哪些维度真的在动
print('=' * 96)
print('逐维度: 该维在 %d 场对局 x 29 天里取过几个不同值' % len(runs))
print('=' * 96)
for i, k in enumerate(KEYS):
    s = set()
    per_day_var = 0
    for d in range(29):
        vs = set()
        for r in runs:
            if r.get(d): vs.add(r[d][-1][i]); s.add(r[d][-1][i])
        if len(vs) > 1: per_day_var += 1
    print('  %-12s 全局取值 %2d 种 %-28s  有 %2d/29 天在不同对局间不同'
          % (k, len(s), str(sorted(s))[:28], per_day_var))
