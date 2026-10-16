# set_state 恒等测试(0905): 从第 t0 步的观测重建局面, 用同样的后续动作续跑, 与原局逐步比钱。
#   A) 我方观测 + 对手 private(测试里可拿到) + 真 seed  => 期望逐元相同(重建正确性)
#   B) 对手 private 置零(在线时看不见)                   => 量在线近似误差(对手卖单会因仓空失败)
#   C) A 但 seed 给错                                     => 量 RNG(草/开店)敏感度
# 与 r5 无关: 我方 vN18a vs pk58(最强非镜像公开族), 训练城。
import os, sys, json, copy
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
SEED = 1510000
ME, OPP = 'vN18a.py', 'v_pk58.py'

def reference():
    a = GA.load_agent(os.path.join(GA.DEV, ME), 'a'); b = GA.load_agent(os.path.join(GA.DEV, OPP), 'b'); g = kagsim.Game(SEED)
    acts = []; money = []; snaps = {}
    for t in range(719):
        o0 = g.observe(0); o1 = g.observe(1)
        if t in (120, 360, 600):
            snaps[t] = (copy.deepcopy(o0), copy.deepcopy(o1.get('private')))
        A = a.agent(o0); B = b.agent(o1); acts.append((A, B))
        f = o0['farms']; money.append((f[0]['money'], f[1]['money']))
        g.step(A, B)
    f = g.observe(0)['farms']; money.append((f[0]['money'], f[1]['money']))
    return acts, money, snaps

def replay_from(t0, obs0, opp_priv, seed_hint, acts):
    g = kagsim.Game(SEED)
    g.set_state(obs0, 0, seed_hint, opp_priv)
    money = []
    for t in range(t0, 719):
        f = g.observe(0)['farms']; money.append((f[0]['money'], f[1]['money']))
        g.step(*acts[t])
    f = g.observe(0)['farms']; money.append((f[0]['money'], f[1]['money']))
    return money

def compare(ref, got, t0, label):
    n = min(len(got), len(ref) - t0)
    first = next((i for i in range(n) if got[i] != ref[t0 + i]), None)
    same = sum(1 for i in range(n) if got[i] == ref[t0 + i])
    print('   %-34s 对齐 %3d 步, 相同 %3d | 首分叉 %s | 终局 我方 %.0f vs 原 %.0f (Δ%+.0f) | 对手 %.0f vs 原 %.0f (Δ%+.0f)' % (
        label, n, same, ('step %d' % (t0 + first)) if first is not None else '无', got[-1][0], ref[-1][0], got[-1][0] - ref[-1][0], got[-1][1], ref[-1][1], got[-1][1] - ref[-1][1]))

acts, money, snaps = reference()
print('参照局 %s vs %s seed %d: 终局 我方 %.0f 对手 %.0f' % (ME, OPP, SEED, money[-1][0], money[-1][1]))
for t0, (obs0, opp_priv) in sorted(snaps.items()):
    print('-- 重建点 step %d (d%d h%d)' % (t0, t0 // 24, t0 % 24))
    compare(money, replay_from(t0, obs0, opp_priv, SEED, acts), t0, 'A 全状态+真seed')
    compare(money, replay_from(t0, obs0, None, SEED, acts), t0, 'B 对手private置零(在线可见性)')
    compare(money, replay_from(t0, obs0, opp_priv, 12345, acts), t0, 'C 全状态+错seed(RNG敏感度)')
