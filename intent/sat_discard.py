# -*- coding: utf-8 -*-
# 卫星块番茄的损耗账:vT7j(打包) vs 镜像 vT7i, 40 种子, 只看触发了卫星块的局:产出(telemetry produced)/ 卖出(sold_by_item)/ 夜里丢弃(discarded)的番茄, 与钱差。
import os, sys, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
B = GA.load_agent('/home/mio/kaggriculture/dev/sub_vT7j_tet.py', 'j'); A = GA.load_agent('/home/mio/kaggriculture/dev/sub_vT7i_tet.py', 'i')
N = int(os.environ.get('NSEEDS', '40')); seeds = [2000003 + 104729 * i for i in range(N)]
rows = []
for seed in seeds:
    for seat in (0, 1):
        g = kagsim.Game(seed)
        for t in range(719):
            ob = g.observe(seat); oa = g.observe(1 - seat)
            b = B.agent(ob); a = A.agent(oa)
            g.step(b, a) if seat == 0 else g.step(a, b)
        sat = B._state.get('sat')
        if sat and isinstance(sat, dict):
            tel = g.telemetry(seat); f = g.observe(0)['farms']
            rows.append((seed, seat, sat['crop'], sat['start'], tel['produced_by_item'].get('TOMATO', 0), tel['sold_by_item'].get('TOMATO', 0), tel['discarded_by_item'].get('TOMATO', 0), tel.get('shed_discarded_units', 0), f[seat]['money'] - f[1 - seat]['money'], sat.get('net')))
for r in rows: print('seed %d 席%d %s@%d 产 %3d 卖 %3d 丢 %3d(仓满丢弃总 %d) 钱差 %+7.0f 投影 %+6.0f' % r)
if rows: print('触发 %d 局: 均产 %.1f 均卖 %.1f 均丢 %.1f 均钱差 %+.0f' % (len(rows), sum(r[4] for r in rows) / len(rows), sum(r[5] for r in rows) / len(rows), sum(r[6] for r in rows) / len(rows), sum(r[8] for r in rows) / len(rows)))
