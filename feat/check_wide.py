# 宽菜单三道检查:
#   1) wide_menu=0 时必须与 vN22a 【逐步逐字节相同】(插补丁进 if-elif 链的前科要求)
#   2) wide_menu=1 时候选集变多少 / 单步延迟(vs actTimeout=1s)
#   3) ⛔ 硬闸: 全程不许对【存活未枯萎作物】发 DIG
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))

print('=== 1) 恒等对照: wide_menu=0 与 wide_menu=1 都必须 == vN22a(不装网络时) ===')
bad = 0
for WM in ({}, {'wide_menu':1}, {'wide_menu':1,'wide_reach':1,'wide_admit':1,'wide_extra':1}):
 for tp in tapes[:3]:
     os.environ['TAPE_FILE'] = tp
     a = GA.load_agent(DEV + '/vN22a.py', 'a')
     b = GA.load_agent(DEV + '/vNE9_bc.py', 'b')
     [b._P.__setitem__(k, v) for k, v in WM.items()]
     o = GA.load_agent(DEV + '/tape_agent.py', 'o')
     g1 = kagsim.Game(int(json.load(open(tp))['seed']))
     g2 = kagsim.Game(int(json.load(open(tp))['seed']))
     first = None
     for i in range(719):
         x1, x2 = g1.observe(0), g2.observe(0)
         a1, a2 = a.agent(x1), b.agent(x2)
         if json.dumps(a1, sort_keys=True) != json.dumps(a2, sort_keys=True):
             bad += 1
             if first is None:
                 first = (os.path.basename(tp), i, json.dumps(a1)[:150], json.dumps(a2)[:150])
             break
         g1.step(a1, o.agent(g1.observe(1)))
         g2.step(a2, o.agent(g2.observe(1)))
     if first:
         print('   ⛔ 旋钮=%s %s 第 %d 步就不同\n      vN22a: %s\n      vNE9 : %s' % ((sorted(WM),) + first))
print('   %s (%d/9 组出现分歧)' % ('恒等 OK' if bad == 0 else '⛔ 不恒等, 加宽候选漏进了原逻辑', bad))
assert bad == 0

print()
print('=== 2) 四旋钮全开: 候选集规模 / 延迟 / DIG 硬闸 ===')
os.environ['TAPE_FILE'] = tapes[0]
os.environ['BC_DUMP'] = '/tmp/wide_probe.jsonl'
os.environ['BC_RATE'] = '1.0'
os.environ['BC_ERR'] = '/tmp/wide_probe.err'
for p in ('/tmp/wide_probe.jsonl', '/tmp/wide_probe.err'):
    if os.path.exists(p):
        os.remove(p)
b = GA.load_agent(DEV + '/vNE9_bc.py', 'w')
for _k in ('wide_menu','wide_reach','wide_admit','wide_extra'): b._P[_k] = 1
o = GA.load_agent(DEV + '/tape_agent.py', 'o')
g = kagsim.Game(int(json.load(open(tapes[0]))['seed']))
lat = []
digs_on_living = 0
mix = collections.Counter()
for i in range(719):
    x = g.observe(0)
    tl = x['farms'][0]['tiles']
    t0 = time.time()
    act = b.agent(x)
    lat.append(time.time() - t0)
    step = x['day'] * 24 + x['hour']
    units = [tuple(x['farms'][0]['farmer'])] + [tuple(h) for h in x['farms'][0]['hands']]
    for j, op in enumerate([act.get('farmer')] + list(act.get('hands') or [])):
        if not op:
            continue
        mix[op[0]] += 1
        if op[0] == 'DIG' and j < len(units):
            ux, uy = units[j]
            t = tl[uy][ux]
            if isinstance(t, dict) and t.get('kind') == 'PLANT':
                ml = t.get('max_lifespan_step', -1)
                # ⛔ ml == -1 是【永不过期】哨兵(草莓/番茄), 不是「已过期」
                if ml is None or ml <= 0 or step < ml:
                    digs_on_living += 1
    g.step(act, o.agent(g.observe(1)))
lat = np.array(lat)
nc = []
for line in open('/tmp/wide_probe.jsonl'):
    try:
        nc.append(len(json.loads(line)['c']))
    except Exception:
        pass
nc = np.array(nc)
print('   候选数: 中位 %d 均值 %.0f p95 %d max %d   [窄菜单时是 中位 185 均值 306 max 1538]'
      % (np.median(nc), nc.mean(), np.percentile(nc, 95), nc.max()))
print('   单步延迟: 均值 %.0f ms  p95 %.0f ms  max %.0f ms  (actTimeout=1000ms)'
      % (1000 * lat.mean(), 1000 * np.percentile(lat, 95), 1000 * lat.max()))
f = g.observe(0)['farms']
print('   本局钱差 %+.0f   PASS %d   DIG %d' % (
    f[0]['money'] - f[1]['money'], mix.get('PASS', 0), mix.get('DIG', 0)))
print('   ⛔ 对【存活未枯萎作物】发 DIG 的次数 = %d  %s' % (
    digs_on_living, 'OK(硬闸生效)' if digs_on_living == 0 else '!! 硬闸漏了'))
if os.path.exists('/tmp/wide_probe.err') and os.path.getsize('/tmp/wide_probe.err'):
    print('   dump 异常:', open('/tmp/wide_probe.err').read()[:400])
assert digs_on_living == 0
