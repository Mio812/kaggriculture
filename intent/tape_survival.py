# -*- coding: utf-8 -*-
# 录带存活率 —— 量「冻结的录像」相对「本人」损失多少。
#
# 触发(0910): 修好错位后, 我方在【更强】的池上反而赢更多(elite 2786-3009 池 40.0%,
#              而 top100 2404-2759 池只有 25.8%; elite 池最高分段更是 61.1%)。方向是反的。
# 已排除: 精英互相压制(elite 池官方终局钱 95k > top100 池 87k, 更高不更低)。
#
# 剩下的解释: 录带是【开环】的, 换了对手就失真。越强、越反应式的 agent, 冻结后掉得越多。
#   存活率 = 录带在本机对我方时的终局钱 / 它在官方那局的终局钱
# 如果 elite 池存活率显著更低 => 录带尺【系统性低估最强对手】, 越往榜顶越量不准。
import os, sys, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'


def _w(args):
    arm, tp = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    m = json.load(open(tp))
    seat = 1 - m['seat']                      # 我方坐对面, 录带回原生席位
    a = GA.load_agent(DEV + '/' + arm, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(m['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0) if seat == 0 else a.agent(o1)
        except Exception:
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(act, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me = f[seat]['money']; tape_now = f[1 - seat]['money']
    return (float(tape_now), float(m['bank']), float(me), float(m['rating']))


if __name__ == '__main__':
    from multiprocessing import Pool
    arm = sys.argv[1] if len(sys.argv) > 1 else 'vN22c.py'
    P = Pool(12, maxtasksperchild=1)
    print('对手 = %s;存活率 = 录带在本机的终局钱 / 它在官方那局的终局钱' % arm)
    print()
    print('%-34s %6s %11s %11s %9s %9s' % ('池', 'n', '官方钱中位', '本机钱中位', '存活率', '我方胜率'))
    print('-' * 88)
    out = {}
    for lab, d in (('top100(2404-2759, 09-02~05)', 'ladder_opp_tapes_top100'),
                   ('elite  (2786-3009, 09-06~07)', 'ladder_opp_tapes_elite')):
        tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/%s/*.json' % d))
        r = P.map(_w, [(arm, t) for t in tapes])
        now = np.array([x[0] for x in r]); off = np.array([x[1] for x in r])
        me = np.array([x[2] for x in r]); rt = np.array([x[3] for x in r])
        surv = now / np.maximum(1.0, off)
        out[lab] = (surv, rt, me > now)
        print('%-34s %6d %11.0f %11.0f %8.2f  %8.1f%%'
              % (lab, len(r), np.median(off), np.median(now), np.median(surv),
                 100.0 * (me > now).mean()), flush=True)
    print()
    print('=' * 88)
    print('存活率 vs 对局时 rating(合并两池, 按 rating 四分位)')
    print('=' * 88)
    S = np.concatenate([out[k][0] for k in out]); R = np.concatenate([out[k][1] for k in out])
    W = np.concatenate([out[k][2] for k in out])
    q = np.percentile(R, [0, 25, 50, 75, 100])
    for i in range(4):
        m = (R >= q[i]) & (R <= q[i + 1] if i == 3 else R < q[i + 1])
        if m.sum():
            print('  rating %4.0f-%4.0f  n=%3d   存活率中位 %.2f   我方胜率 %5.1f%%'
                  % (q[i], q[i + 1], m.sum(), np.median(S[m]), 100.0 * W[m].mean()))
    c = np.corrcoef(R, S)[0, 1]
    print()
    print('  corr(对局时 rating, 存活率) = %+.3f  %s'
          % (c, '⇒ 越强的对手冻结后掉得越多, 录带尺系统性低估榜顶' if c < -0.1 else ''))
    P.close(); P.join()
