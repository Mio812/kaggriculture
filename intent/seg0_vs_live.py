# -*- coding: utf-8 -*-
# Segment-0 搜索结果的【活体】复核 —— 唯一有资格宣布"架构翻盘"的那把尺。
#
# 为什么必须有这一关(0911 亲手量到的两次教训):
#   ① 录带尺的排序与天梯不一致(r5 天梯比 vN22c 高 1000 分, 录带池上量不出差别)。
#   ② 整局路线在录带池上搜到 +8.3pp, 换成活体对手是 −1.4pp —— 增益完全不转移。
#   ⇒ 任何"在金牌录带池上变强了"的结论, 不过活体这关就不算数。
#
# 被测形态: vN22p(前 144 步放搜出来的开局)+ 保温接管(前缀期空转调用 vN22c 喂热状态)。
# 对照必须有两条: ① vN22c 自己的前 144 步(= 活体 vN22c 的身份基线) ② 活体 vN22c 本人。
import os, sys, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OUT = '/mnt/d/kaggle/data/index/routes'
LEN = 144
LIVE = [('vF1_r5.py', 2460), ('tt_pub.py', 1642), ('vN22c.py', 1368),
        ('vN22a.py', 1249), ('vN14a.py', 1134), ('vN12n.py', 1022)]
_A = None


def _agent():
    global _A
    if _A is None:
        sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
        os.environ['OPENING'] = '<mem>'; os.environ['OPEN_LEN'] = str(LEN)
        os.environ['OPEN_GUARD'] = '1'
        import grand_arena as GA
        _A = GA.load_agent(DEV + '/vN22p.py', 'p')
    return _A


def _w(args):
    kind, payload, opp, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    b = GA.load_agent(DEV + '/' + opp, 'o')
    if kind == 'live':
        a = GA.load_agent(DEV + '/' + payload, 'a'); p = None
    else:
        a = _agent(); p = payload
        a._OPEN = p; a._OPEN_KEY = '<mem>'
        for mod in ('_PX', '_PT', '_LAST', '_ROUTE', '_ZONES', '_KEEP'):
            d = getattr(a._BASE, mod, None)
            if isinstance(d, dict):
                d.clear()
                if mod == '_PX':
                    d.update({'hist': {}, 'hh': {}})
    g = kagsim.Game(int(seed))
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        obs = o0 if seat == 0 else o1
        if kind != 'live' and i < LEN:
            try:
                a._BASE.agent(obs)          # 保温
            except Exception:
                pass
        try:
            A = a.agent(obs)
        except Exception:
            A = dict(PASS)
        try:
            B = b.agent(o1 if seat == 0 else o0)
        except Exception:
            B = dict(PASS)
        g.step(A, B) if seat == 0 else g.step(B, A)
    f = g.observe(0)['farms']
    return float(f[seat]['money'] - f[1 - seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '10'))
    SEEDS = [1000003 + 7919 * (i + 1200) for i in range(N)]     # 新种子块, 全 < 2510000
    arms = [('open', json.load(open(OUT + '/seed_route_vN22c.json'))[:LEN], 'vN22c 自己的开局(基线)')]
    bp = OUT + '/seg0_best.json'
    if os.path.exists(bp):
        arms.append(('open', json.load(open(bp))['acts'], '★ 搜出来的开局'))
    arms.append(('live', 'vN22c.py', '活体 vN22c'))

    print('Segment-0 活体复核:%d 种子 × 双席 = %d 局/对手;接管点 step %d' % (N, 2 * N, LEN))
    print()
    P = Pool(12, maxtasksperchild=2)
    hdr = '%-24s' % '臂'
    for o, r in LIVE:
        hdr += ' %13s' % ('%s(%d)' % (o.replace('.py', '')[:7], r))
    hdr += ' %9s' % '总胜率'
    print(hdr); print('-' * len(hdr))
    res = {}
    for kind, payload, nm in arms:
        line = '%-24s' % nm[:24]
        tw = tn = 0
        for opp, _ in LIVE:
            d = np.array(P.map(_w, [(kind, payload, opp, s, st)
                                    for s in SEEDS for st in (0, 1)]), float)
            w = int((d > 0).sum()); tw += w; tn += len(d)
            line += ' %7.1f%%(%2d)' % (100.0 * w / len(d), w)
        line += ' %8.1f%%' % (100.0 * tw / tn)
        res[nm] = (tw, tn)
        print(line, flush=True)
    P.close(); P.join()
    print()
    print('=' * 78)
    ks = list(res)
    base = res[ks[0]]
    for k in ks[1:]:
        print('  %-24s vs 基线: %+.1fpp' % (k, 100.0 * (res[k][0] / res[k][1] - base[0] / base[1])))
    print('=' * 78)
    json.dump({k: list(v) for k, v in res.items()}, open(OUT + '/seg0_vs_live.json', 'w'))
