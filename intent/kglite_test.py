# -*- coding: utf-8 -*-
# kglite 验收(0914 J0):① 整局 rollout 与 kagsim.run_episode 逐美元一致(精英语料双席对局 N 局);
#   ② d12 快照:kagsim observe → encode_state → kg_set_state → 续跑终局 == kagsim 原局;③ 计时;④ 指定店序;⑤ telemetry 一致。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine'); import kglite
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
lib, C = kglite.load(); print('lib', lib is not None, C)
N = int(os.environ.get('N', '60'))
files = sorted(glob.glob('/mnt/d/kaggle/data/analysis/tapes_all/*_s0.json'))
pairs = []
for f in files:
    g = f[:-8] + '_s1.json'
    if os.path.exists(g): pairs.append((f, g))
    if len(pairs) >= N: break
print('双席对局 %d' % len(pairs))
ok1 = ok2 = ok5 = 0; t_enc = t_roll = 0.0; bad = []
for f0, f1 in pairs:
    P0 = json.load(open(f0)); P1 = json.load(open(f1)); T0, T1 = P0['tape'], P1['tape']; seed = int(P0['seed'])
    # kagsim 参照
    g = kagsim.Game(seed)
    for t in range(719): g.step(T0[t], T1[t])
    ref = (g.observe(0)['farms'][0]['money'], g.observe(1)['farms'][1]['money']); tel_ref = g.telemetry(0)
    # ① 整局
    t0 = time.time(); A = kglite.encode_tape(T0, 719, C); B = kglite.encode_tape(T1, 719, C); t_enc += time.time() - t0
    L = kglite.Lite(seed); t0 = time.time(); m0, m1, n = L.rollout(A, B, 719); t_roll += time.time() - t0
    if (m0, m1) == ref: ok1 += 1
    else: bad.append((os.path.basename(f0), ref, (m0, m1)))
    # ⑤ telemetry
    tl = L.telemetry(0)
    if all(tl['produced'][k] == tel_ref['produced_by_item'].get(k, 0) for k in kglite.ITEM_NAMES[:9]) and tl['refused_hire'] == tel_ref['refused_hire'] and abs(tl['sell_revenue'] - tel_ref['sell_revenue']) < 1e-6: ok5 += 1
    # ② d12 快照(kagsim 观测 → 我方 private 精确 + 对手 private 也给)
    g2 = kagsim.Game(seed)
    for t in range(288): g2.step(T0[t], T1[t])
    o0 = g2.observe(0); o1 = g2.observe(1)
    L2 = kglite.Lite(seed); L2.set_state(o0, 0, seed, o1.get('private'))
    m0b, m1b, nb = L2.rollout(A[288 * C['REC']:], B[288 * C['REC']:], 719 - 288)
    if (m0b, m1b) == ref: ok2 += 1
    elif len(bad) < 6: bad.append(('d12 ' + os.path.basename(f0), ref, (m0b, m1b)))
print('① 整局一致 %d/%d | ② d12 快照续跑一致 %d/%d | ⑤ telemetry 一致 %d/%d' % (ok1, len(pairs), ok2, len(pairs), ok5, len(pairs)))
print('   编码 %.1f ms/带  rollout %.2f ms/局' % (1000 * t_enc / (2 * len(pairs)), 1000 * t_roll / len(pairs)))
for b in bad[:6]: print('   不一致:', b)
# ③ 计时:同一 d12 状态 500 次续跑(含 set_flat)
f0, f1 = pairs[0]; P0 = json.load(open(f0)); P1 = json.load(open(f1)); T0, T1 = P0['tape'], P1['tape']; seed = int(P0['seed'])
A = kglite.encode_tape(T0, 719, C); B = kglite.encode_tape(T1, 719, C)
g2 = kagsim.Game(seed)
for t in range(288): g2.step(T0[t], T1[t])
S = kglite.encode_state(g2.observe(0), 0, C, g2.observe(1).get('private'))
L = kglite.Lite(seed); t0 = time.time()
for i in range(500):
    L.set_flat(S, seed); L.rollout(A[288 * C['REC']:], B[288 * C['REC']:], 431)
print('③ 500 次 d12→终局(set_flat + rollout): %.2f s = %.2f ms/次' % (time.time() - t0, 2 * (time.time() - t0)))
# ④ 指定店序
kglite.set_shop_schedule(['PET_CAFE'] * 8); L = kglite.Lite(seed); L.set_flat(S, 0); m = L.rollout(A[288 * C['REC']:], B[288 * C['REC']:], 431)
S2 = L.observe_flat(); print('④ 全 PET_CAFE 店序续跑: 钱 %s 终局店 %s' % (m[:2], [kglite.SHOPS[int(x)] for x in S2[4:12] if x >= 0]))
kglite.set_shop_schedule([])
# 往返:observe_flat → set_flat → 续跑 == 直接续跑
L = kglite.Lite(seed); L.set_flat(S, seed); F = L.observe_flat(); L3 = kglite.Lite(seed); L3.set_flat(F, seed)
print('往返一致:', L3.rollout(A[288 * C['REC']:], B[288 * C['REC']:], 431)[:2] == L.rollout(A[288 * C['REC']:], B[288 * C['REC']:], 431)[:2])
