# -*- coding: utf-8 -*-
# vT8 单局调试:vs 指定对手(env 配置的 dev_vT7)或 PASS, 打印每次重解耗时、每日钱、终局钱, 以及 DP 卖单与路线卖单的总量对照。
import os, sys, json, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
seed = int(os.environ.get('SEED', '1000003')); opp_env = dict(kv.split('=', 1) for kv in os.environ.get('OPP_ENV', '').split(',') if '=' in kv)
for k in list(os.environ):
    if k.startswith('VT7_'): os.environ.pop(k)
B = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT8.py', 'b8')
for k, v in opp_env.items(): os.environ[k] = v
A = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'a7') if opp_env else None
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(seed); tmax = 0; tsum = 0; sold = {}
for i in range(719):
    ob = g.observe(0); oa = g.observe(1)
    t0 = time.time(); b = B.agent(ob); dt = time.time() - t0; tmax = max(tmax, dt); tsum += dt
    a = A.agent(oa) if A else PASS
    for m in (b.get('market') or []):
        if m and len(m) > 2 and m[0] == 'SELL': sold[m[1]] = sold.get(m[1], 0) + int(m[2])
    g.step(b, a)
    if i % 72 == 71 or i == 718:
        f = g.observe(0)['farms']; print('step %3d 我 %7.0f 对手 %7.0f' % (i, f[0]['money'], f[1]['money']))
f = g.observe(0)['farms']
print('终局 我 %.0f 对手 %.0f 差 %+.0f | agent 单步 max %.3fs 总 %.1fs | 卖单总量 %s' % (f[0]['money'], f[1]['money'], f[0]['money'] - f[1]['money'], tmax, tsum, {k: v for k, v in sold.items() if v < 5000}))
