# -*- coding: utf-8 -*-
# 番茄块调试:同一 seed 下 路线(vT7 合壳) 有/无 TOMBLOCK 各跑一局(对手 PASS 或 env 指定的镜像对手), 逐日打印 SE 两行格子状态、番茄工动作、番茄卖量、钱差;异常直接打印。
import os, sys, json, traceback, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
seed = int(os.environ.get('SEED', '1000003'))
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1', 'VT7_DEAD_STOCK': '1'}
def load(tag, extra):
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base); os.environ.update(extra)
    return GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', tag)
B = load('tb', {'VT7_TOMBLOCK': '1', 'VT7_TB_MIN_PF': os.environ.get('PF', '0')})
A = load('nb', {})
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
# 把 B 的 _tomblock 包一层打印异常
_orig = B._tomblock
def wrapped(obs, step, T, a, mkt):
    try: return _orig(obs, step, T, a, mkt)
    except Exception:
        traceback.print_exc(); raise
B._tomblock = wrapped
def run(agent, label):
    g = kagsim.Game(seed); sold = 0; money_by_day = {}
    for t in range(719):
        o = g.observe(0); act = agent.agent(o)
        for m in (act.get('market') or []):
            if m and len(m) > 2 and m[0] == 'SELL' and m[1] == 'TOMATO': sold += min(int(m[2]), int((o['private']['shed'] or {}).get('TOMATO', 0) or 0))
        g.step(act, PASS)
        if t % 24 == 23 or t == 718: money_by_day[t // 24] = g.observe(0)['farms'][0]['money']
        if label == 'tb' and t % 24 == 23 and 18 <= t // 24 <= 29:
            f = g.observe(0)['farms'][0]; tb = agent._state.get('tb') or {}
            row = []
            for (x, y) in [(5, 5), (7, 5), (9, 5), (5, 6), (7, 6), (9, 6)]:
                tt = f['tiles'][y][x]
                row.append('%s' % (('T%d%s' % (int(tt.get('yield_units', 0)), 'w' if tt.get('watered_today') else '')) if isinstance(tt, dict) and tt.get('crop') == 'TOMATO' else (tt.get('kind', '?')[:2] if isinstance(tt, dict) else str(tt)[:2])))
            print('  d%2d on=%s idx=%s hands=%d 钱 %7.0f 仓番茄 %2d 肥 %2d 种子 %s | SE 样格 %s' % (t // 24, tb.get('on'), tb.get('idx'), len(f['hands']), f['money'], (g.observe(0)['private']['shed'] or {}).get('TOMATO', 0), (g.observe(0)['private']['shed'] or {}).get('FERTILIZER', 0), g.observe(0)['private']['seeds'].get('TOMATO'), ' '.join(row)))
    return g.observe(0)['farms'][0]['money'], sold, money_by_day
mb, sb, db = run(B, 'tb'); ma, sa, da = run(A, 'nb')
print('seed %d: 有番茄块 终局 %.0f(卖番茄 %d) vs 无 %.0f  差 %+.0f | 逐日差 %s' % (seed, mb, sb, ma, mb - ma, ' '.join('d%d:%+.0f' % (d, db[d] - da[d]) for d in (18, 20, 22, 24, 26, 27, 28, 29))))
