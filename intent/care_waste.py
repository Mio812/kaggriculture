# -*- coding: utf-8 -*-
# README L80: 「pending_care_bonus 被每动物的 max_held(yield_units 上限)间接封顶」
#   => 当 yield_units + pending_care_bonus 已经顶到 max_held 时, 再 CARE 一次是【纯浪费一个动作】。
# agent 从不读 pending_care_bonus(source_diff.py 实测: 0 处) => 它不可能知道。
# 本脚本量: 每局有多少次 CARE 落在已经封顶的动物上。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
MAXH = {'GOOSE': 4, 'COW': 6, 'SHEEP': 6}
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:8]

tot = collections.Counter()
for tp in TAPES:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'c'); b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        # 建位置->tile 索引
        T = {}
        for y, row in enumerate(o0['farms'][0]['tiles']):
            for x, t in enumerate(row):
                if isinstance(t, dict) and t.get('animal'): T[(x, y)] = t
        units = [tuple(o0['farms'][0]['farmer'])] + [tuple(h) for h in (o0['farms'][0].get('hands') or [])]
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        for u, opn in zip(units, ops):
            if not opn or opn[0] != 'CARE': continue
            t = T.get(u)
            tot['CARE 总数'] += 1
            if not t:
                tot['CARE 打空(格上无动物)'] += 1; continue
            if t.get('cared_today'):
                tot['CARE 重复(今日已照料)'] += 1; continue
            mh = MAXH.get(t.get('animal'), 6)
            yu = t.get('yield_units', 0) or 0
            pb = t.get('pending_care_bonus', 0) or 0
            if yu + pb >= mh:
                tot['⛔ CARE 白干(银行已封顶)'] += 1
            elif yu + pb == mh - 1:
                tot['CARE 最后一格(边际有效)'] += 1
            else:
                tot['CARE 有效'] += 1
            if not t.get('fed_today'):
                tot['(其中)当日未喂 => 当晚不入账'] += 1
        g.step(act, b.agent(o1))
n = float(len(TAPES))
print('=== vN22c, %d 条录带均值 ===' % len(TAPES))
base = tot['CARE 总数'] / n
for k in ['CARE 总数', 'CARE 有效', 'CARE 最后一格(边际有效)', '⛔ CARE 白干(银行已封顶)',
          'CARE 重复(今日已照料)', 'CARE 打空(格上无动物)', '(其中)当日未喂 => 当晚不入账']:
    v = tot.get(k, 0) / n
    print('  %-32s %7.1f 次/局  (%4.1f%%)' % (k, v, 100.0 * v / max(1e-9, base)))
