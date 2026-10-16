# -*- coding: utf-8 -*-
# 关键歧义: 录带对手的动作固定, 但它的【产量】未必固定 —— 它的 FEED 要从市场买麦(受价格与现金影响),
# 且引擎 L666/L681: sum(shed)>=100 时 BUY_PRODUCT/BUY_ANIMAL 直接失败。
# 若对手的羊群/牛群在两个 run 里不同, 那「压制」就不是我们能直接控的量, 而是一条反馈回路。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
TAPE = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105468805_35d567.json'
DEV = '/home/mio/kaggriculture/dev'

def run(path):
    os.environ['TAPE_FILE'] = TAPE
    a = GA.load_agent(path, 'c'); b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(TAPE))['seed']))
    out = []
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        if step % 24 == 23:
            of = o0['farms'][1]
            an = collections.Counter()
            for row in (of.get('tiles') or []):
                for t in (row if isinstance(row, list) else [row]):
                    if isinstance(t, dict) and t.get('animal'): an[t['animal']] += 1
            sh = of.get('shed') or {}
            out.append((step // 24, dict(an), sum(sh.values()), sh.get('WOOL', 0), sh.get('MILK', 0),
                        sh.get('WHEAT', 0), of.get('money')))
        g.step(act, b.agent(o1))
    return out

A = run(DEV + '/vN22a.py'); B = run(DEV + '/vN22c.py')
print('=' * 100)
print('对手(录带)的畜群与仓储 —— 动作固定, 但产能是否也固定?')
print('=' * 100)
print('%3s | %-22s %-22s | %11s %11s | %s' % ('日', 'vN22a 下对手畜群', 'vN22c 下对手畜群', 'a仓总/羊毛', 'c仓总/羊毛', '对手钱 a / c'))
for ra, rb in zip(A, B):
    fa = ' '.join('%s%d' % (k[0], v) for k, v in sorted(ra[1].items()))
    fb = ' '.join('%s%d' % (k[0], v) for k, v in sorted(rb[1].items()))
    mark = ' <<<' if ra[1] != rb[1] else ''
    print('%3d | %-22s %-22s | %5d/%-5d %5d/%-5d | %7d %7d%s'
          % (ra[0], fa, fb, ra[2], ra[3], rb[2], rb[3], ra[6], rb[6], mark))
d = sum(1 for ra, rb in zip(A, B) if ra[1] != rb[1])
print()
print('=> 畜群构成在 %d/%d 天上不同' % (d, len(A)))
print('=> 仓满(>=100, 会堵死买饲料/买牲畜)的天数: vN22a 下 %d 天, vN22c 下 %d 天'
      % (sum(1 for r in A if r[2] >= 100), sum(1 for r in B if r[2] >= 100)))
