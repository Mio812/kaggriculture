# -*- coding: utf-8 -*-
# 关键复核:`plan_crossover` 的 3.3σ 变号是用 h2h vs vN22c 量的,
# 而 0910b 刚证明 h2h vs 单一对手会产出【克制策略】而非强度。
# ⇒ 那个变号有可能本身就是 h2h 伪影。这里在【真实录带对手池】上重做同一个分层对照。
#
# 若在录带池上仍变号 => 条件化计划的机制是真的, 问题只在搜索的噪声地板(46 局 ±7.4pp);
# 若不变号        => `plan_crossover` 是伪影, 整条「按簇换计划」的立论要撤回。
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'


def _clu(args):
    tp, = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'a'); b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(6 * 24):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    sh = list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])
    return tp, ('YARN' if 'YARN_STORE' in sh else 'NOYARN')


def _run(args):
    knobs, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'a')
    for k, v in knobs:
        assert k in a._P, k
        a._P[k] = v
    b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(a.agent(o0), b.agent(o1))
        else:
            g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


if __name__ == '__main__':
    from multiprocessing import Pool
    tapes = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json')) + \
            [f for f in sorted(glob.glob(AN + '/ladder_opp_tapes_new/*.json'))
             if '765581' not in os.path.basename(f)]
    P = Pool(12)
    cl = dict(P.map(_clu, [(t,) for t in tapes]))
    G = collections.defaultdict(list)
    for t, c in cl.items():
        G[c] += [(t, 0), (t, 1)]
    print('录带池簇划分: ' + ' '.join('%s %d 局' % (k, len(v)) for k, v in sorted(G.items())), flush=True)
    base = {}
    for c, gs in G.items():
        base[c] = np.array(P.map(_run, [([], t, s) for t, s in gs]), float)
    print()
    print('=' * 92)
    print('同一旋钮在两个簇上的效应(真实录带对手, 配对)')
    print('=' * 92)
    print('%-22s %26s %26s %s' % ('臂', 'NOYARN', 'YARN', '变号?'))
    ARMS = [('melon_cap=8', [('melon_cap', 8)]), ('melon_cap=16', [('melon_cap', 16)]),
            ('melon_cap=23', [('melon_cap', 23)]),
            ('cap_sheep=8', [('cap_sheep', 8)]), ('cap_sheep=16', [('cap_sheep', 16)]),
            ('tomato_n=5', [('tomato_n', 5)])]
    for nm, kn in ARMS:
        out = {}
        for c, gs in G.items():
            d = np.array(P.map(_run, [(kn, t, s) for t, s in gs]), float) - base[c]
            se = d.std(ddof=1) / math.sqrt(len(d))
            out[c] = (d.mean(), se, len(d))
        a_, b_ = out.get('NOYARN'), out.get('YARN')
        z = abs(a_[0] - b_[0]) / math.sqrt(a_[1] ** 2 + b_[1] ** 2)
        cross = ('★ 变号(组间 %.1fσ)' % z) if (a_[0] > 0) != (b_[0] > 0) else ('同号(组间 %.1fσ)' % z)
        print('%-22s %+10.0f ± %-6.0f (n=%2d) %+10.0f ± %-6.0f (n=%2d) %s'
              % (nm, a_[0], a_[1], a_[2], b_[0], b_[1], b_[2], cross), flush=True)
