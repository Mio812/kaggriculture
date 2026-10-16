# -*- coding: utf-8 -*-
# 用「直接对打」重测今天全部被否掉的臂 —— 验证这把新尺子说不说同样的话。
# 若结论一致而误差小 5 倍 => 我们一整天都在用一把不必要地噪的仪器。
# ⚠️ 定位: 自家血统 h2h 是【选择用的高分辨率筛子】, 不是【强度证据】(doctrine 一·1)。
#         强度仍须由录带尺 + 真·留出集否决。两级制。
import os, sys, json, time, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'

def _w(args):
    (fa, ka), (fb, kb), seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/' + fa, 'a'); b = GA.load_agent(DEV + '/' + fb, 'b')
    for k, v in ka:
        assert k in a._P, k
        a._P[k] = v
    for k, v in kb:
        assert k in b._P, k
        b._P[k] = v
    g = kagsim.Game(int(seed))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: x = a.agent(o0)
        except Exception: x = {'farmer': ['PASS'], 'hands': [], 'market': []}
        try: y = b.agent(o1)
        except Exception: y = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(x, y)
    f = g.observe(0)['farms']
    return (f[0]['money'], f[1]['money'])

def parse(spec):
    nm, rest = spec.split('=', 1); parts = rest.split(':')
    return nm, (parts[0], [(kv.split('=')[0], float(kv.split('=')[1]) if '.' in kv.split('=')[1] else int(kv.split('=')[1])) for kv in parts[1:] if kv])

if __name__ == '__main__':
    from multiprocessing import Pool
    base = parse(sys.argv[1]); arms = [parse(s) for s in sys.argv[2:]]
    import os as _o
    _off = int(_o.environ.get('SEED_OFF', '0'))
    SEEDS = [1000003 + 7919 * (i + _off) for i in range(40)]
    P = Pool(12)
    print('直接对打 vs %s:每臂 40 种子 x 双席 = 80 局' % base[0])
    print('%-18s %10s %10s %12s %s' % ('臂', '胜/80', '胜率', '钱差±SE', '判决'))
    print('-' * 78)
    for nm, spec in arms:
        r0 = P.map(_w, [(spec, base[1], s) for s in SEEDS])     # 臂在席位0
        r1 = P.map(_w, [(base[1], spec, s) for s in SEEDS])     # 臂在席位1
        d = np.array([x[0] - x[1] for x in r0] + [x[1] - x[0] for x in r1], float)
        w = int((d > 0).sum()); n = len(d)
        se = d.std(ddof=1) / math.sqrt(n)
        sig = abs(d.mean()) / se if se else 0
        print('%-18s %10s %9.1f%% %+7.0f±%-5.0f %s'
              % (nm, '%d/%d' % (w, n), 100. * w / n, d.mean(), se,
                 ('★★ 明显更好' if d.mean() > 0 and sig > 2.8 else
                  ('⛔ 明显更差' if d.mean() < 0 and sig > 2.8 else '不显著'))))
