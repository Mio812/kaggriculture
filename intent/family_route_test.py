# -*- coding: utf-8 -*-
# 家族路线强度测试 + 口径校正。
#
# 疑点(0910h):我们测挖来的路线得 0-6%,而 thomastschinkel 自报单条固定回放 84.6%。
#   差异可能是【口径】:
#     他:32 个【全新种子】, 双方都是回放 => 两边同样失真, 对称
#     我们:用【录带自己的种子】 => 对手在语境内、我方路线在语境外 => 单边失真
#   本脚本同时跑两种口径, 把口径差和族效应分开。
#
# 依据分族(intent/family.py):194 段 → 56 个开局,最大族 44 条(23%)。
# 「Group your replays by their opening before you rank them by strength.」
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
G = '/mnt/d/kaggle/data/gold_pool'
FULL_DIR = '/mnt/d/kaggle/data/index/family_full'


def _mine_full(args):
    ep, seat = args
    f = os.path.join(G, 'replays', '%s.json' % ep)
    if not os.path.exists(f):
        return None
    try:
        d = json.load(open(f))
    except Exception:
        return None
    st = d.get('steps') or []
    if len(st) < 720:
        return None
    acts = []
    for t in range(719):
        a = st[t + 1][seat].get('action')   # 回放里 action 是【产生】该观测的动作 => 整体前移一步(0910 逐字节验证 40/40)
        if not isinstance(a, dict):
            return None
        acts.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    nm = 'fam_%s_s%d.json' % (ep, seat)
    json.dump({'acts': acts, 'ep': ep, 'seat': seat, 'bank': d['rewards'][seat]},
              open(os.path.join(FULL_DIR, nm), 'w'))
    return nm


def _eval(args):
    opening, tp, seat, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    if opening:
        os.environ['OPENING'] = opening
    else:
        os.environ.pop('OPENING', None)
    os.environ['OPEN_LEN'] = '719'; os.environ['OPEN_GUARD'] = '1'
    os.environ['TAPE_FILE'] = tp
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/vN22p.py', 'a')
    b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(int(seed))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        A = a.agent(o0) if seat == 0 else a.agent(o1)
        g.step(A, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), A)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


def pool(n=12):
    from multiprocessing import Pool
    return Pool(n, maxtasksperchild=1)


if __name__ == '__main__':
    os.makedirs(FULL_DIR, exist_ok=True)
    fam = json.load(open('/mnt/d/kaggle/data/index/family_top.json'))
    mem = fam['members'][:10]
    print('最大族 %s,取 bank 最高的 %d 名挖整局路线' % (fam['hash'], len(mem)), flush=True)
    P = pool()
    made = [x for x in P.map(_mine_full, [(m['ep'], m['seat']) for m in mem]) if x]
    P.close(); P.join()
    print('挖出 %d 条整局路线' % len(made), flush=True)

    tapes = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json'))[:12]
    FRESH = [1000003 + 7919 * (i + 400) for i in range(12)]

    for tag, mode in (('A 口径:录带自己的种子(单边失真)', 'own'),
                      ('B 口径:全新种子(双方同样失真, = 他的测法)', 'fresh')):
        jobs_base = []
        for i, tp in enumerate(tapes):
            sd = int(json.load(open(tp))['seed']) if mode == 'own' else FRESH[i]
            jobs_base += [(tp, s, sd) for s in (0, 1)]
        P = pool()
        base = np.array(P.map(_eval, [(None, t, s, sd) for t, s, sd in jobs_base]), float)
        P.close(); P.join()
        bw = int((base > 0).sum())
        print()
        print('=' * 80)
        print('%s   基线 纯 vN22c:胜 %d/%d = %.1f%%  钱 %+.0f'
              % (tag, bw, len(base), 100.0 * bw / len(base), base.mean()), flush=True)
        print('=' * 80)
        rows = []
        P = pool()
        for nm in made:
            pth = os.path.join(FULL_DIR, nm)
            d = np.array(P.map(_eval, [(pth, t, s, sd) for t, s, sd in jobs_base]), float)
            rows.append((int((d > 0).sum()), float(d.mean()), nm))
        P.close(); P.join()
        rows.sort(reverse=True)
        for w, m, nm in rows[:6]:
            print('  %-30s 胜 %2d/%d = %5.1f%%  钱 %+9.0f'
                  % (nm[:30], w, len(base), 100.0 * w / len(base), m), flush=True)
        print('  ★ 最好 %d/%d = %.1f%%(基线 %.1f%%)'
              % (rows[0][0], len(base), 100.0 * rows[0][0] / len(base), 100.0 * bw / len(base)), flush=True)
