# -*- coding: utf-8 -*-
# 录带路由器活体测试:TAPE_FILE 指定的录带(原生席位)vs 指定对手, N 个全新种子, 报钱差与胜场;VT_GUARD=0 关护栏做对照。
import os, sys, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def _g(args):
    tape, opp, seed, agent_path = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    os.environ['TAPE_FILE'] = tape
    import kagsim, grand_arena as GA
    seat = int(json.load(open(tape)).get('seat', 0))
    tag = os.path.basename(tape).replace('.json', '').replace('_', '')
    a = GA.load_agent(agent_path, 'vt_' + tag)
    b = GA.load_agent(DEV + '/' + opp, 'tlo_' + opp.replace('.py', ''))
    g = kagsim.Game(int(seed))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            A = a.agent(o0 if seat == 0 else o1)
        except Exception:
            A = dict(PASS)
        try:
            B = b.agent(o1 if seat == 0 else o0)
        except Exception:
            B = dict(PASS)
        if seat == 0:
            g.step(A, B)
        else:
            g.step(B, A)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return float(me), float(op)


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '16'))
    SEEDS = [1000003 + 7919 * (i + 5000) for i in range(N)]
    tapes = sys.argv[1:]
    OPPS = os.environ.get('OPPS', 'vF1_r5.py,vN22c.py').split(',')
    AG = os.environ.get('AGENT', '/mnt/d/kaggle/kaggriculture/dev_vT1.py')
    P = Pool(12, maxtasksperchild=2)
    t0 = time.time()
    for tp in tapes:
        j = json.load(open(tp))
        print('== 录带 %s 席%d %s bank %.0f (原局 %s)' % (os.path.basename(tp), j.get('seat', 0), j.get('name'), j.get('bank') or 0, j.get('day')))
        for o in OPPS:
            r = P.map(_g, [(tp, o, s, AG) for s in SEEDS])
            me = np.array([x[0] for x in r])
            op = np.array([x[1] for x in r])
            print('   vs %-10s 我 %7.0f 对 %7.0f 钱差 %+8.0f 胜 %2d/%d' % (o.replace('.py', ''), me.mean(), op.mean(), (me - op).mean(), int((me > op).sum()), N), flush=True)
    P.close()
    P.join()
    print('[%.0fs]' % (time.time() - t0))
