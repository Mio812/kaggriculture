# -*- coding: utf-8 -*-
# 本体 E0b(0914):路线录带的逐日轨迹(参照系)。kagsim 单机重放路线 RID, 每天 h0 记录 钱/作物普查/畜/草/仓/当日收入与支出/累计产量,
#   与编译器的逐日日志逐行对照, 找现金流分岔点。用法: RID=0 python intent/route_trajectory.py
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
RID = int(os.environ.get('RID', '0')); T = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(1000003)


def census(tiles):
    crops = collections.Counter(); animals = collections.Counter(); weeds = 0; sample = None
    for row in tiles:
        for c in row:
            if c is None or c == 'LOCKED': continue
            if isinstance(c, str):
                if c == 'WEED': weeds += 1
                else: crops[c[:4]] += 1
                continue
            if isinstance(c, dict):
                if sample is None: sample = c
                if c.get('animal'): animals[str(c['animal'])[:4]] += 1
                elif c.get('crop'): crops[str(c['crop'])[:4]] += 1
                elif c.get('type') in ('COOP', 'PASTURE'): pass
                elif c.get('type') == 'WEED': weeds += 1
                else: crops[str(c.get('type') or c.get('kind'))[:4]] += 1
    return dict(crops), dict(animals), weeds, sample


prev = None; rows = []
for t in range(719):
    o = g.observe(0); f = o['farms'][0]; d = t // 24; h = t % 24
    if h == 0:
        tel = g.telemetry(0); cr, an, wd, sample = census(f['tiles']); priv = o.get('private') or {}
        shed = priv.get('shed') or priv.get('storage') or {}
        shed_total = sum(int(v) for v in shed.values()) if isinstance(shed, dict) else -1
        rev = tel['sell_revenue'] - (prev['sell_revenue'] if prev else 0); spend = tel['total_spend'] - (prev['total_spend'] if prev else 0)
        rows.append((d, f['money'], cr, an, wd, shed_total, rev, spend, len(f['hands'])))
        if d == 1: print('样例 tile:', sample, '| private keys:', list(priv.keys())[:8], '| shed:', {k: v for k, v in shed.items() if v} if isinstance(shed, dict) else shed)
        prev = tel
    a = T[t] if t < len(T) else PASS
    g.step(a, PASS)
print('路线 %d 逐日(h0): 钱 | 作物 | 畜 | 草 | 仓 | 前一日收入/支出 | 雇工数(h0=0)' % RID)
for d, m, cr, an, wd, sh, rev, sp, nh in rows:
    print('  d%02d 钱 %6.0f 作物 %s 畜 %s 草 %d 仓 %d 收 %6.0f 支 %6.0f' % (d, m, cr, an, wd, sh, rev, sp))
tel = g.telemetry(0); print('终局钱 %.0f 收入 %.0f 支出 %.0f 产量 %s' % (g.observe(0)['farms'][0]['money'], tel['sell_revenue'], tel['total_spend'], {k: v for k, v in tel['produced_by_item'].items() if v}))
