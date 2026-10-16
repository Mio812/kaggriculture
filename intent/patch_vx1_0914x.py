# -*- coding: utf-8 -*-
# 0914x(从 aurax7 shop_router_reactive_v4 / 讨论区提取的机制, 全部 env 门控):
#   ① VX_COND=1 条件投资:d12 起若 毛线店 ≥ 2 且 毛价 ≥ 220 且 麦价 ≤ 45 ⇒ 羊目标 +6(一局只触发一次);
#                        d9-10 若 奶价 ≥ 毛价 且 无毛线店 ⇒ 当日计划要买的羊改买牛。
#   ② VX_ECOFEED=1 经济喂养:产品价 × 1.25 < 麦价 且该畜昨天喂过 ⇒ 今天不喂不照料(只收肥/收货), 隔天喂防逃(Zhongyi 局 19 头畜每天吃 $817 的麦产 $1 的毛奶)。
#   ③ VX_SELLFIRST=1 非 h0 小时卖单排在买单前(同一步内先卖后买, 现金当步可用)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """    need_a = {k: max(0, min(int(p['buy_' + k]), int(PLAN[29][k])) - have_a[k]) for k in ANIMAL}
"""
new1 = """    need_a = {k: max(0, min(int(p['buy_' + k]), int(PLAN[29][k])) - have_a[k]) for k in ANIMAL}
    if COND:
        _shops0 = list((obs.get('town') or {}).get('unlocked_shops') or [])
        _yarn = _shops0.count('YARN_STORE')
        _pw = float(px.get('WOOL', 200) or 200); _pm = float(px.get('MILK', 160) or 160); _pwh = float(px.get('WHEAT', 25) or 25)
        if day >= 12 and not S.get('cond_sheep') and _yarn >= 2 and _pw >= 220 and _pwh <= 45:
            S['cond_sheep'] = 6                                     # ① d12 毛线店 ≥2 且毛价高麦价低:加 6 羊
        if S.get('cond_sheep'):
            need_a['SHEEP'] = max(need_a['SHEEP'], int(PLAN[29]['SHEEP']) + int(S['cond_sheep']) - have_a['SHEEP'])
        if 9 <= day <= 10 and _yarn == 0 and _pm >= _pw and need_a['SHEEP'] > 0:
            need_a['COW'] += need_a['SHEEP']; need_a['SHEEP'] = 0     # ① d9 无毛线店且奶价 ≥ 毛价:羊改牛
"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """    for tile, a in animals.items():
        ops = ['FEED', 'CARE', 'COLLECT_FERTILIZER']
        if a['y'] > 0:
            ops = ['HARVEST'] + ops
        groups.append((tile, ops, 1, True, False, 0))
"""
new2 = """    _PRODUCT0 = {'COW': 'MILK', 'SHEEP': 'WOOL', 'GOOSE': 'EGG'}
    for tile, a in animals.items():
        ops = ['FEED', 'CARE', 'COLLECT_FERTILIZER']
        wn = 1
        if ECOFEED and a['unfed'] == 0 and day <= 27:
            _pp = float(px.get(_PRODUCT0.get(a['kind'], 'MILK'), 100) or 100)
            if _pp * 1.25 < float(px.get('WHEAT', 25) or 25):
                ops = ['COLLECT_FERTILIZER']; wn = 0                 # ② 产品不值饲料钱:今天不喂(昨天喂过, 不会逃)
        if a['y'] > 0:
            ops = ['HARVEST'] + ops
        groups.append((tile, ops, wn, True, False, 0))
"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """    pend = S.setdefault('pending', [])
    pend += orders
    out = pend[:10]
    del pend[:len(out)]
    if len(out) < 10:
        out += _sells(obs, day, hour)[:10 - len(out)]
"""
new3 = """    pend = S.setdefault('pending', [])
    pend += orders
    if SELLFIRST and hour != 0:
        sl = _sells(obs, day, hour)
        out = sl[:max(0, 10 - min(len(pend), 4))]                   # ③ 先卖后买(给买单至少留 4 个位)
        room = 10 - len(out)
        out += pend[:room]; del pend[:room]
    else:
        out = pend[:10]
        del pend[:len(out)]
        if len(out) < 10:
            out += _sells(obs, day, hour)[:10 - len(out)]
"""
assert old3 in s; s = s.replace(old3, new3)

old4 = """HOURLY = os.environ.get('VX_HOURLY', '0') == '1'                 # 逐小时派工(0914w)"""
new4 = """HOURLY = os.environ.get('VX_HOURLY', '0') == '1'                 # 逐小时派工(0914w)
COND = os.environ.get('VX_COND', '0') == '1'                     # 条件投资(0914x)
ECOFEED = os.environ.get('VX_ECOFEED', '0') == '1'               # 经济喂养(0914x)
SELLFIRST = os.environ.get('VX_SELLFIRST', '0') == '1'           # 先卖后买(0914x)"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
