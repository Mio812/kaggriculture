# 引擎探针: 番茄/胡萝卜/莓/麦 单株机制 —— d1 各种 1 株(相邻格), 每天浇水(可选施肥), 有产出就收, 记 每日 yield 与 卖价; 对手 PASS
import sys, os
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import kagsim
kagsim.set_fixed_shops(True)
def run(crop, fert):
    g = kagsim.Game(1520000); total = 0; log = []; rev = 0.0; seeds_bought = False; planted = False
    for si in range(720):
        d, h = divmod(si, 24); o = g.observe(0); f = o['farms'][0]; priv = o.get('private') or {}; px = (o.get('market') or {}).get('prices') or {}
        A = {'farmer': ['PASS'], 'hands': [], 'market': []}
        tgt = (4, 3); fx, fy = f['farmer']
        if d == 0 and h == 0: A['market'] = [['BUY_SEED', crop, 1]] + ([['BUY_PRODUCT', 'FERTILIZER', 6]] if fert else [])
        tt = f['tiles'][tgt[1]][tgt[0]]
        if (fx, fy) != tgt: A['farmer'] = ['NORTH'] if fy > tgt[1] else (['SOUTH'] if fy < tgt[1] else (['WEST'] if fx > tgt[0] else ['EAST']))
        elif tt is None and (priv.get('seeds') or {}).get(crop, 0) > 0 and d >= 1: A['farmer'] = ['PLANT', crop]
        elif isinstance(tt, dict) and tt.get('kind') == 'PLANT':
            yu = tt.get('yield_units', 0)
            if h == 8 and yu > 0 and (crop != 'MELON' or (d - tt.get('planted_day', d)) >= 10): A['farmer'] = ['HARVEST']; total += yu; log.append((d, yu)); rev += yu * float(px.get(crop, 0))
            elif h == 9 and fert and tt.get('fertilized_until_day', -1) < d and (priv.get('inventories') or [{}])[0].get('FERTILIZER', 0) > 0: A['farmer'] = ['FERTILIZE']
            elif h == 10 and not tt.get('watered_today'): A['farmer'] = ['WATER']
            elif h == 12 and fert and (priv.get('inventories') or [{}])[0].get('FERTILIZER', 0) == 0 and (priv.get('shed') or {}).get('FERTILIZER', 0) > 0:
                A['farmer'] = ['PASS']
        # 卖出: 手上的产品每小时全卖(在仓里才可卖: 夜里自动入库)
        for it in (crop,):
            q = (priv.get('shed') or {}).get(it, 0)
            if q > 0: A['market'].append(['SELL', it, q])
        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': []})
    o = g.observe(0); tt = o['farms'][0]['tiles'][3][4]
    return total, log, o['farms'][0]['money'], tt
for crop in ('TOMATO', 'CARROT', 'STRAWBERRY', 'WHEAT'):
    for fert in (False, True):
        total, log, money, tt = run(crop, fert)
        print('%-10s 施肥=%d: 收 %2d 单位 (收割 %d 次) 终钱 %.0f | 前 8 次收割(日,件): %s | 末态 %s' % (crop, fert, total, len(log), money, log[:8], {k: tt.get(k) for k in ('kind', 'crop', 'yield_units', 'planted_day')} if isinstance(tt, dict) else tt))
