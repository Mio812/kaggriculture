"""为什么 V 的留出 MAE 好 3.3 倍却在环里不兑现 —— 直接量规划器真正需要的那个量。

规划器不需要"绝对值准",它需要"在**同一个 t0、17 个候选之间**,截断值的排序 = 全程值的排序"。
本探针在规划器自己的 rollout 分布上(冻结对手 FAT + PASS + 在线供给流)量三件事:
  ① 真值     v_true(c)  = 同一 rollout 一直跑到 719 的钱差(TV=0, 无终值)
  ② tv1 截断 v1(c)      = 跑到 t0+168 + 手写终值代理
  ③ tv3 截断 v3(c)      = 同一个 t0+168 的状态 + 学习型 V 的 v_me
报: 与真值的 Pearson/Spearman、argmax 的真值遗憾(regret)、以及绝对偏差(证明 V 的确更准)。
"""
import os, sys, json, copy, time, math, argparse
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools_win')
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import planner_proto2 as PP
import grand_arena as GA

DEV = GA.DEV


def spear(a, b):
    def rk(v):
        s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
        for j, i in enumerate(s): r[i] = j
        return r
    return pear(rk(a), rk(b))


def pear(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n
    va = sum((x - ma) ** 2 for x in a); vb = sum((x - mb) ** 2 for x in b)
    if va <= 0 or vb <= 0: return float('nan')
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(va * vb)


def roll(seed, obs0, t0, cand, stream, shops, H):
    """跑到 t0+H, 取 (ob_H, 钱差_H); 再一路跑到 719, 取全程钱差。返回 (ob_H, val_H_nomoney..., val_true)"""
    import kagsim
    kagsim.set_shop_schedule(shops)
    g = kagsim.Game(seed); g.set_state(obs0, 0, seed + 7919, PP.FAT)
    kagsim.set_shop_schedule([])
    m = GA.load_agent(os.path.join(DEV, PP.ME), 'rp%d' % int(time.time() * 1e6 % 1e9))
    m._W = tuple(cand) if cand else ()
    obH = None; t_end = min(719, t0 + H)
    for t in range(t0, 719):
        A = m.agent(g.observe(0))
        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': stream[t - t0]})
        if t + 1 == t_end: obH = copy.deepcopy(g.observe(0))
    fin = g.observe(0)['farms']
    fH = obH['farms']
    return obH, fH[0]['money'] - fH[1]['money'], fin[0]['money'] - fin[1]['money']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seeds', default='1510000,1520000,1530000')
    ap.add_argument('--days', default='3,9,15,21')
    ap.add_argument('--H', type=int, default=168)
    a = ap.parse_args()
    import kagsim
    kagsim.set_fixed_shops(False)          # 与 --real-shops 同条件
    PP.REAL_SHOPS = True; PP.HORIZON = a.H; PP.EVERY = 24; PP.OBJ = 'pwin'
    dirs = [tuple((1.0 if j == i else 0.0) * s for j in range(8)) for i in range(8) for s in (+1.0, -0.6)]
    cands = [()] + dirs[:16]
    rows = []
    print('%-9s %-4s %8s %8s %8s %8s %9s %9s' % ('seed', 'day', 'r_tv1', 'r_tv3', 'sp_tv1', 'sp_tv3', 'regret1', 'regret3'))
    for seed in [int(x) for x in a.seeds.split(',')]:
        me = GA.load_agent(os.path.join(DEV, PP.ME), 'a'); op = GA.load_agent(os.path.join(DEV, 'v_pk58.py'), 'b')
        g = kagsim.Game(seed); hist = []; orders = []
        for d in [int(x) for x in a.days.split(',')]:
            while g.observe(0)['day'] * 24 + g.observe(0)['hour'] < d * 24:
                o = g.observe(0); hist.append(copy.deepcopy(o))
                A = me.agent(o); orders.append(A.get('market') or [])
                g.step(A, op.agent(g.observe(1)))
            t0 = d * 24
            obs0 = copy.deepcopy(g.observe(0)); shops = list((obs0.get('town') or {}).get('unlocked_shops') or [])
            stream = PP.OnlineStream(PP.infer_opp_stream(hist, orders, t0, 30 - d))
            v1 = []; v3 = []; vt = []; md = []
            for c in cands:
                obH, mdiff, true = roll(seed, obs0, t0, c, stream, shops, a.H)
                md.append(mdiff)
                v1.append(mdiff + PP._terminal_value(obH))
                v3.append(mdiff + PP._learned_terminal_value(obH))
                vt.append(true)
            best_t = max(vt)
            r1 = vt[max(range(len(v1)), key=lambda i: v1[i])]; r3 = vt[max(range(len(v3)), key=lambda i: v3[i])]

            def sd(v):
                m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
            # 只看"终值那一项"在 17 个候选之间的分散度(去掉共同的 money_diff), 以及它有几个不同取值
            tv1s = [x - y for x, y in zip(v1, [mm for mm in md])]; tv3s = [x - y for x, y in zip(v3, [mm for mm in md])]
            rows.append((seed, d, pear(v1, vt), pear(v3, vt), spear(v1, vt), spear(v3, vt), best_t - r1, best_t - r3,
                         sum(abs(x - y) for x, y in zip(v1, vt)) / len(vt), sum(abs(x - y) for x, y in zip(v3, vt)) / len(vt),
                         sd(vt), sd(md), sd(tv1s), sd(tv3s), len(set(round(x, 3) for x in tv3s)),
                         pear(tv1s, [t - m for t, m in zip(vt, md)]), pear(tv3s, [t - m for t, m in zip(vt, md)])))
            print('%-9d %-4d %8.3f %8.3f %8.3f %8.3f %9.0f %9.0f' % rows[-1][:8])
    print()
    for i, nm in ((2, 'Pearson'), (4, 'Spearman')):
        print('%-9s tv1 均 %.3f   tv3 均 %.3f   (tv3 更好的格 %d/%d)' % (
            nm, sum(r[i] for r in rows) / len(rows), sum(r[i + 1] for r in rows) / len(rows),
            sum(1 for r in rows if r[i + 1] > r[i]), len(rows)))
    print('%-9s tv1 均 %+.0f   tv3 均 %+.0f   (越小越好)' % ('argmax遗憾', sum(r[6] for r in rows) / len(rows), sum(r[7] for r in rows) / len(rows)))
    print('%-9s tv1 均 %8.0f   tv3 均 %8.0f   (⚠ 双方都缺"对手终值"这一共同项, 只能内部比)' % (
        '绝对偏差', sum(r[8] for r in rows) / len(rows), sum(r[9] for r in rows) / len(rows)))
    print()
    print('—— 局内分辨力(17 个候选之间, 同一 t0)——')
    print('真值 sd 均 %8.0f   截断时钱差 sd 均 %8.0f' % (sum(r[10] for r in rows) / len(rows), sum(r[11] for r in rows) / len(rows)))
    print('终值项 sd:  tv1 均 %8.0f   tv3 均 %8.0f   tv3 的不同取值个数 均 %.1f/17' % (
        sum(r[12] for r in rows) / len(rows), sum(r[13] for r in rows) / len(rows), sum(r[14] for r in rows) / len(rows)))
    g1 = [r[15] for r in rows if r[15] == r[15]]; g3 = [r[16] for r in rows if r[16] == r[16]]
    print('终值项 与 (真值−截断钱差) 的相关: tv1 均 %+.3f (n=%d)   tv3 均 %+.3f (n=%d)  ← 这是终值唯一该干的活' % (
        sum(g1) / len(g1), len(g1), sum(g3) / len(g3), len(g3)))
    json.dump([list(r) for r in rows], open('/tmp/vgate/rank_probe.json', 'w'))


if __name__ == '__main__':
    main()
