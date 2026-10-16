# DROP 审计(第一性): 引擎每天结束自动把所有背包倒进仓库(L878 _drop_inventories_to_shed),
#   超过 shedCapacity=100 的部分丢弃。
# 反事实: 白天 DROP 只是把东西【提前】从背包挪进仓库 —— 当晚的总量(仓内+全体背上)与是否 DROP 无关。
#   ⇒ 任何一天只要 h23 总量 ≤ 100, 那天的所有 DROP 都是【可证明浪费】的工时。
# 问四件事:
#   D1 每局 DROP 多少次? (台账: 156 h/局, 顶尖 29)
#   D2 当晚总量分布, 100 上限被逼近过吗?
#   D3 有多少 DROP 发生在「当晚不会超限」的日子 = 可证明浪费
#   D4 真超限的那些日子, 白天 DROP 救回了多少件? (DROP 的真实价值)
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
CAP = 100
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:8]


def audit(path, kn=None):
    per_game_drops = []
    night = []
    day_rec = []          # (drops_that_day, night_load)
    for tp in tapes:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(path, 'c')
        for k, v in (kn or {}).items():
            a._P[k] = v
        b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        nd_day = collections.Counter()
        nl_day = {}
        tot = 0
        for _ in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            d, h = o0['day'], o0['hour']
            pri = o0.get('private') or {}
            load = sum((pri.get('shed') or {}).values()) + sum(
                sum(x.values()) for x in (pri.get('inventories') or []) if x)
            if h == 23:
                nl_day[d] = load
                night.append(load)
            act = a.agent(o0)
            n = sum(1 for op in [act.get('farmer')] + list(act.get('hands') or [])
                    if op and op[0] == 'DROP')
            nd_day[d] += n
            tot += n
            g.step(act, b.agent(o1))
        per_game_drops.append(tot)
        for d, n in nd_day.items():
            if n:
                day_rec.append((n, nl_day.get(d, 0)))
    return np.array(per_game_drops), np.array(night), day_rec


for name, path, kn in (('vN22a', DEV + '/vN22a.py', None),):
    pg, nl, dr = audit(path, kn)
    print('=== %s (%d 条录带) ===' % (name, len(tapes)))
    print('D1  DROP %.0f 次/局(工时台账 156 h/局, 顶尖 29)' % pg.mean())
    print('D2  当晚总量(仓内+背上): 中位 %.0f 均 %.0f p90 %.0f max %.0f  | 上限 %d'
          % (np.median(nl), nl.mean(), np.percentile(nl, 90), nl.max(), CAP))
    print('    超上限的夜晚 %.1f%%   超 80 的 %.1f%%   超 50 的 %.1f%%'
          % (100 * (nl > CAP).mean(), 100 * (nl > 80).mean(), 100 * (nl > 50).mean()))
    tot = sum(n for n, _ in dr)
    for thr, lab in ((CAP, '当晚不超 100'), (80, '当晚 ≤80')):
        w = sum(n for n, L in dr if L <= thr)
        print('D3  %s 的日子里发生的 DROP: %d / %d = **%.0f%%** -> 折 %.0f h/局 可证明浪费'
              % (lab, w, tot, 100.0 * w / max(1, tot), 156.0 * w / max(1, tot)))
    over = [(n, L) for n, L in dr if L > CAP]
    print('D4  真正超限的日子共 %d 天, 那些天的 DROP %d 次(DROP 的全部真实价值都在这里)'
          % (len(over), sum(n for n, _ in over)))
