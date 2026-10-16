# 推理侧三道验证(全过才允许上尺子):
#   1) numpy 前向 vs torch: 在【同一批验收行】上 top-1 必须复现 0.7892
#   2) one-hot 映射表: vNE4 里的 _NK_/_NO_/_NCW_ 必须与 collect.py 的 KINDS/OBJS/NC 逐项相同
#   3) 活体对局: bc_mode=1 跑满 719 步 0 异常, 报单步延迟(vs actTimeout=1s)与动作分布
import os, sys, glob, json, time, re
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import collect as CL
import grand_arena as GA
import kagsim

NET = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/eng_net_clone_B.npz'
SUB = sys.argv[2] if len(sys.argv) > 2 else 'Bv'
os.environ['ENG_NET'] = NET
mod = GA.load_agent('/home/mio/kaggriculture/dev/vNE4.py', 'v')

print('=== 1) numpy 前向 vs torch(权重/归一化/矩阵乘) ===')
m = mod._net_load()
fs = sorted(glob.glob('/home/mio/kaggriculture/bcdata/%s/*.npz' % SUB))
hit = n = 0
for f in fs:
    z = np.load(f)
    G, C, off, Y = z['G'], z['C'].astype(np.float32), z['off'], z['Y']
    g = (G - m['gmu']) / m['gsd']
    gz = np.maximum(0, np.maximum(0, g @ m['g0W'] + m['g0b']) @ m['g1W'] + m['g1b'])
    Cn = (C - m['cmu']) / m['csd']
    cz = np.maximum(0, Cn @ m['c0W'] + m['c0b'])
    tail = cz @ m['h0W'][128:]
    gp = gz @ m['h0W'][:128] + m['h0b']
    for i in range(len(Y)):
        u = np.maximum(0, tail[off[i]:off[i + 1]] + gp[i])
        if int((u @ m['h1W'] + m['h1b'])[:, 0].argmax()) == Y[i]:
            hit += 1
    n += len(Y)
print('   numpy top-1 = %.4f  (n=%d)  [torch 训练脚本报的是 0.7892 / 0.5685]' % (hit / n, n))

print('=== 2) one-hot 映射表逐项对齐 ===')
ok = (mod._NK_ == CL.KINDS) and (mod._NO_ == CL.OBJS) and (mod._NCW_ == CL.NC)
print('   KINDS 同 %s | OBJS 同 %s | NC %d==%d %s' % (
    mod._NK_ == CL.KINDS, mod._NO_ == CL.OBJS, mod._NCW_, CL.NC, 'OK' if ok else '!! 不一致'))
assert ok

print('=== 3) 活体对局(bc_mode=1) ===')
err = '/tmp/eng_err.txt'
if os.path.exists(err):
    os.remove(err)
os.environ['ENG_ERR'] = err
mod._P['bc_mode'] = 1
tp = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[0]
os.environ['TAPE_FILE'] = tp
opp = GA.load_agent('/home/mio/kaggriculture/dev/tape_agent.py', 'o')
g = kagsim.Game(int(json.load(open(tp))['seed']))
lat = []
import collections
mix = collections.Counter()
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    t0 = time.time()
    a0 = mod.agent(o0)
    lat.append(time.time() - t0)
    mix[(a0.get('farmer') or ['PASS'])[0]] += 1
    for h in (a0.get('hands') or []):
        mix[(h or ['PASS'])[0]] += 1
    g.step(a0, opp.agent(o1))
lat = np.array(lat)
f = g.observe(0)['farms']
print('   跑满 719 步, 异常文件: %s' % ('有内容 !!' if os.path.exists(err) and os.path.getsize(err) else '无(0 异常)'))
print('   单步延迟 均值 %.0f ms  p95 %.0f ms  max %.0f ms   (actTimeout=1000ms)' % (
    1000 * lat.mean(), 1000 * np.percentile(lat, 95), 1000 * lat.max()))
print('   本局钱 我 %.0f vs 对手 %.0f  钱差 %+.0f' % (f[0]['money'], f[1]['money'], f[0]['money'] - f[1]['money']))
print('   动作分布 top10:', mix.most_common(10))
if os.path.exists(err) and os.path.getsize(err):
    print('--- ENG_ERR 前 800 字 ---')
    print(open(err).read()[:800])
