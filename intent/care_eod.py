# -*- coding: utf-8 -*-
# 引擎 _daily_refresh_animals / README L77: 【日终】时 fed AND cared 才 +1 银行;
#   当天没喂 => 那次 CARE 的动作【完全白花】(而且不喂两天动物还会跑)。
# 上一版量的是「CARE 时刻尚未喂」= 顺序, 不是浪费。这版在 hour 23 结算口量真浪费。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:8]

def run(who):
    tot = collections.Counter()
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(DEV + '/vN22c.py', 'c'); b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        for step in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            act = a.agent(o0)
            if step % 24 == 23:                     # 日终结算前的最后一刻
                for row in o0['farms'][who]['tiles']:
                    for t in (row if isinstance(row, list) else [row]):
                        if not (isinstance(t, dict) and t.get('animal')): continue
                        f_, c_ = bool(t.get('fed_today')), bool(t.get('cared_today'))
                        tot['动物·日'] += 1
                        if f_ and c_: tot['✅ 喂+照料 => 银行 +1'] += 1
                        elif f_ and not c_: tot['喂了没照料 => 少存一格'] += 1
                        elif c_ and not f_: tot['⛔ 照料了没喂 => CARE 白花'] += 1
                        else: tot['⛔ 既没喂也没照料'] += 1
            g.step(act, b.agent(o1))
    return tot

t = run(0)
n = float(len(TAPES)); base = t['动物·日'] / n
print('=== vN22c 日终结算口径, %d 条录带均值 ===' % len(TAPES))
for k in ['动物·日', '✅ 喂+照料 => 银行 +1', '喂了没照料 => 少存一格',
          '⛔ 照料了没喂 => CARE 白花', '⛔ 既没喂也没照料']:
    v = t.get(k, 0) / n
    print('  %-34s %7.1f /局  (%4.1f%%)' % (k, v, 100.0 * v / max(1e-9, base)))
print()
print('  => 白花的 CARE 动作 ≈ %.0f 个/局' % (t.get('⛔ 照料了没喂 => CARE 白花', 0) / n))
print('  => 只差一个 FEED 就能变成银行 +1 的动物·日 ≈ %.0f /局' % (t.get('⛔ 照料了没喂 => CARE 白花', 0) / n))
