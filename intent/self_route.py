# -*- coding: utf-8 -*-
# 决定性前置实验:**我们自己的**片段能不能跨局复用?
#
# USER 0910:「全量搜索应该只用强者的数据,而且空间的稀疏问题没解决」。
# 读 policy.cpp(0909u)给出稀疏问题的一个解:他们的搜索空间不是动作, 是【12 条录带里选哪条】——
#   离散、极小。我们不能用他们的带(嫁接),挖来的带又不迁移(0909v:整局重放 −19k~−118k)。
# 唯一没试过的:**用 vN22c 自己产生的片段建库** —— 它天生与我方经济结构自洽。
#
# 但前提必须先验:0909v 证明【反应式玩家的录像换局即崩】。vN22c 也是反应式。
#   若我们自己的开局片段换局也崩 => 路线库这条对我们根本不成立, 稀疏问题无解, 该方向关闭。
#   若不崩 => 库可建, 搜索空间从 719 步动作压缩成「K 选 1」。
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
OUT = '/mnt/d/kaggle/data/index/self_openings'
LEN = 144


def _rec(args):
    """在录带局 tp 上跑 vN22c, 录下前 LEN 步的动作 + 终局钱差。"""
    tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'a'); b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    rec = []
    for t in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        A = a.agent(o0) if seat == 0 else a.agent(o1)
        if t < LEN:
            rec.append({'farmer': A.get('farmer') or ['PASS'],
                        'hands': list(A.get('hands') or []),
                        'market': list(A.get('market') or [])})
        g.step(A, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), A)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return tp, seat, rec, me - op


def _play(args):
    """opening=None => 活体 vN22c;否则前 LEN 步重放该开局(用 vN22p 的重放器)。"""
    opening, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    if opening:
        os.environ['OPENING'] = opening
    else:
        os.environ.pop('OPENING', None)
    os.environ['OPEN_LEN'] = str(LEN); os.environ['OPEN_GUARD'] = '1'
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22p.py', 'a'); b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        A = a.agent(o0) if seat == 0 else a.agent(o1)
        g.step(A, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), A)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    tapes = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json')) + \
            [f for f in sorted(glob.glob(AN + '/ladder_opp_tapes_new/*.json'))
             if '765581' not in os.path.basename(f)]
    G = [(t, s) for t in tapes for s in (0, 1)]
    P = Pool(12)
    print('① 录 vN22c 自己的开局(%d 局)' % len(G), flush=True)
    rec = P.map(_rec, G)
    live = np.array([r[3] for r in rec], float)
    print('   活体 vN22c:胜 %d/%d = %.1f%%  钱差均 %+.0f'
          % (int((live > 0).sum()), len(live), 100.0 * (live > 0).mean(), live.mean()), flush=True)
    rec.sort(key=lambda r: -r[3])
    picks = []
    for tp, seat, r, d in rec[:6]:
        nm = 'self_%s_s%d.json' % (os.path.basename(tp)[:-5], seat)
        json.dump({'acts': r, 'src': tp, 'seat': seat, 'diff': d}, open(os.path.join(OUT, nm), 'w'))
        picks.append((os.path.join(OUT, nm), d, tp))
    print('   取钱差最高的 6 条开局:%s' % ' '.join('%+.0f' % p[1] for p in picks), flush=True)

    print()
    print('② 换局重放(排除该开局自己那一局)', flush=True)
    print('%-34s %10s %10s %14s %s' % ('开局(源局钱差)', '胜/局', '胜率', '钱差均 ± SE', '相对活体'), flush=True)
    print('-' * 92, flush=True)
    for pth, d0, src in picks:
        gg = [(t, s) for t, s in G if t != src]
        r = np.array(P.map(_play, [(pth, t, s) for t, s in gg]), float)
        se = r.std(ddof=1) / math.sqrt(len(r))
        # 活体在同一子集上的基线
        lv = np.array([x[3] for x in rec if x[0] != src], float)
        dd = r.mean() - lv.mean()
        print('%-34s %10s %9.1f%% %+8.0f ± %-5.0f %+8.0f %s'
              % (os.path.basename(pth)[:34] + '(%+.0f)' % d0, '%d/%d' % (int((r > 0).sum()), len(r)),
                 100.0 * (r > 0).mean(), r.mean(), se, dd,
                 '★ 好于活体' if dd > 2 * se else ('⛔ 差于活体' if dd < -2 * se else '≈ 活体')), flush=True)
