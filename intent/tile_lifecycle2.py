# -*- coding: utf-8 -*-
# 逐日地块生灭账本 —— 查「到 d25 我们比强者少 13 格在产作物」的物理去向。
#
# 靶子由 0910 共性提取给出(三强者全部同向):
#   d25 作物 我方 40 / 强者 53(+32%) · d25 杂草 我方 17 / 强者 7(−58%) · d15 空地 6 / 3(−59%)
# 而 DIG(挖草)这个解释【已被否】(`tk_dig` 48 城 +1.11pp p≈0.35、录带尺 −565)
#   ⇒ 那 13 格的来源尚未被拆开。
#
# 四个待查断层(USER 定):
#   ① 脱水死亡率:PLANT → WEED 的转移数与时点
#   ② 种子断供:空地是因为没种子, 还是有种子没去种
#   ③ 换茬空窗:地块从「空」到「重新播种」平均隔几步
#   ④ 视界恐惧:d20 之后新建作物速度是否断崖
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'


def classify(t):
    if t is None: return 'EMPTY'
    if isinstance(t, str): return 'LOCKED'
    if isinstance(t, dict):
        k = t.get('kind')
        if k == 'PLANT': return 'P:' + str(t.get('crop'))
        if k == 'WEED': return 'WEED'
        if t.get('animal'): return 'ANIMAL'
        return 'STRUCT'
    return '?'


def _w(args):
    opp, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    me = GA.load_agent(DEV + '/vN22c.py', 'm')
    op = GA.load_agent(DEV + '/' + opp, 'o')
    g = kagsim.Game(int(seed))
    # 每方: 上一步的格状态 + 事件计数
    prev = [None, None]; prev_age = [dict(), dict()]
    emptied_at = [dict(), dict()]          # 格 -> 变空的 step
    ev = [collections.Counter(), collections.Counter()]
    lat = [[], []]
    seeds_zero = [0, 0]
    plant_by_day = [collections.Counter(), collections.Counter()]
    for t in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        obs_me = o0 if seat == 0 else o1
        try: A = me.agent(obs_me)
        except Exception: A = dict(PASS)
        try: B = op.agent(o1 if seat == 0 else o0)
        except Exception: B = dict(PASS)
        if True:                                            # 逐步追踪(日快照会漏掉同日 PLANT→WEED→PLANT)
            day = t // 24
            for w in (0, 1):
                idx = (seat if w == 0 else 1 - seat)
                f = obs_me['farms'][idx]
                cur = {}; age = {}
                for y, row in enumerate(f['tiles']):
                    for x, tt in enumerate(row):
                        cur[(x, y)] = classify(tt)
                        if isinstance(tt, dict) and tt.get('kind') == 'PLANT':
                            age[(x, y)] = day - (tt.get('planted_day') or day)
                if prev[w] is not None:
                    for c, s1 in cur.items():
                        s0 = prev[w].get(c)
                        if s0 is None or s0 == s1: continue
                        if s0.startswith('P:') and s1 == 'WEED':
                            ev[w]['变草 PLANT→WEED'] += 1
                            _cr = s0[2:]; _ag = prev_age[w].get(c, -1)
                            ev[w]['变草_' + _cr] += 1
                            if _cr == 'STRAWBERRY' and _ag >= 16: ev[w]['其中_莓过期'] += 1
                            elif _cr == 'MELON' and _ag >= 12: ev[w]['其中_瓜过期'] += 1
                            elif _cr == 'TOMATO' and _ag >= 11: ev[w]['其中_番茄过期'] += 1
                            elif _cr == 'WHEAT' and _ag >= 5: ev[w]['其中_麦过期'] += 1
                            else: ev[w]['其中_脱水(未到寿)'] += 1
                        elif s0.startswith('P:') and s1 == 'EMPTY':
                            ev[w]['收完 PLANT→EMPTY'] += 1
                            emptied_at[w][c] = t
                        elif s0 == 'WEED' and s1 == 'EMPTY':
                            ev[w]['挖草 WEED→EMPTY'] += 1
                            emptied_at[w][c] = t
                        elif s0 == 'EMPTY' and s1.startswith('P:'):
                            ev[w]['补种 EMPTY→PLANT'] += 1
                            plant_by_day[w][day] += 1
                            if c in emptied_at[w]:
                                lat[w].append(t - emptied_at[w].pop(c))
                        elif s0 == 'WEED' and s1.startswith('P:'):
                            ev[w]['草上直种'] += 1
                        elif s0 == 'EMPTY' and s1 in ('STRUCT', 'ANIMAL'):
                            ev[w]['建棚'] += 1
                prev[w] = cur; prev_age[w] = age
            # 种子断供(只有我方 private 可见)
            pv = obs_me.get('private') or {}
            if sum((pv.get('seeds') or {}).values()) == 0:
                seeds_zero[0] += 1
        g.step(A, B) if seat == 0 else g.step(B, A)
    f = g.observe(0)['farms']
    return (dict(ev[0]), dict(ev[1]), lat[0], lat[1], seeds_zero[0],
            dict(plant_by_day[0]), dict(plant_by_day[1]))


if __name__ == '__main__':
    from multiprocessing import Pool
    NS = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    OPP = sys.argv[2] if len(sys.argv) > 2 else 'vF1_r5.py'
    SEEDS = [1000003 + 7919 * (i + 500) for i in range(NS)]
    jobs = [(OPP, s, seat) for s in SEEDS for seat in (0, 1)]
    print('地块生灭账本:vN22c vs %s,%d 种子 × 双席 = %d 局' % (OPP, NS, len(jobs)), flush=True)
    P = Pool(12, maxtasksperchild=1)
    res = P.map(_w, jobs)
    n = float(len(res))
    A = collections.Counter(); B = collections.Counter()
    la, lb = [], []
    sz = 0
    pa = collections.Counter(); pb = collections.Counter()
    for ea, eb, l0, l1, s0, p0, p1 in res:
        A.update(ea); B.update(eb); la += l0; lb += l1; sz += s0
        pa.update(p0); pb.update(p1)
    print()
    print('=' * 84)
    print('一、地块状态转移(每局均值)')
    print('=' * 84)
    print('%-24s %10s %10s %10s' % ('转移', '我方', '强者', '差'))
    for k in ('补种 EMPTY→PLANT', '收完 PLANT→EMPTY', '变草 PLANT→WEED', '其中_莓过期', '其中_瓜过期', '其中_番茄过期', '其中_麦过期', '其中_脱水(未到寿)', '挖草 WEED→EMPTY', '草上直种', '建棚'):
        x, y = A[k] / n, B[k] / n
        print('%-24s %10.1f %10.1f %+10.1f' % (k, x, y, x - y))
    print()
    print('=' * 84)
    print('二、换茬空窗期(格从空到重新种上,单位:步)')
    print('=' * 84)
    for nm, l in (('我方', la), ('强者', lb)):
        if not l: print('  %s 无样本' % nm); continue
        s = sorted(l)
        print('  %-4s n=%4d  中位 %.0f  均值 %.1f  p90 %.0f  ≥24 步(1天)的占 %.0f%%'
              % (nm, len(l), s[len(s) // 2], sum(l) / len(l), s[int(len(s) * .9)],
                 100.0 * sum(1 for x in l if x >= 24) / len(l)))
    print()
    print('  我方「手上零种子」的天数:%.1f 天/局(共 30 天)' % (sz / n))
    print()
    print('=' * 84)
    print('三、逐日补种速度(视界恐惧检查)')
    print('=' * 84)
    print('%-6s %8s %8s   %-6s %8s %8s' % ('日', '我方', '强者', '日', '我方', '强者'))
    for d in range(0, 15):
        d2 = d + 15
        print('%-6d %8.2f %8.2f   %-6d %8.2f %8.2f'
              % (d, pa[d] / n, pb[d] / n, d2, pa[d2] / n, pb[d2] / n))
    e1 = sum(pa[d] for d in range(20, 30)) / n
    e2 = sum(pb[d] for d in range(20, 30)) / n
    m1 = sum(pa[d] for d in range(10, 20)) / n
    m2 = sum(pb[d] for d in range(10, 20)) / n
    print()
    print('  d10-19 补种 我方 %.1f / 强者 %.1f;d20-29 我方 %.1f / 强者 %.1f' % (m1, m2, e1, e2))
    print('  晚期/中期 比值:我方 %.2f  强者 %.2f  %s'
          % (e1 / max(1e-9, m1), e2 / max(1e-9, m2),
             '⇒ 我方晚期塌得更狠(视界恐惧)' if e1 / max(1e-9, m1) < e2 / max(1e-9, m2) else '⇒ 无视界恐惧证据'))
