# -*- coding: utf-8 -*-
# 0914p(C 线:把空转工时变成产出):
#   ① VX_WATER_DAILY=1:所有作物每天浇(空转 1,300 步/局 vs 路线 519;天天浇 = 不会枯死、事件日加成必生效, Majkel 莓 76% 天天浇);
#   ② VX_TAIL_CARROT=1:d≥25 起把空格全种萝卜(3 天一轮, $20 种子换 3-4 件 × $35-50;路线季末卖萝卜 126 件, 我们 12)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """        if pl['dry'] >= 1 or in_window or age <= 0 or event_day:
"""
new1 = """        if pl['dry'] >= 1 or in_window or age <= 0 or event_day or WATER_DAILY:
"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """    count = collections.Counter(pl['crop'] for tile, pl in plots.items() if tile not in dying)
    deficit = {c: max(0, int(p['plant_' + c]) - count[c]) for c in CROPS}
"""
new2 = """    count = collections.Counter(pl['crop'] for tile, pl in plots.items() if tile not in dying)
    deficit = {c: max(0, int(p['plant_' + c]) - count[c]) for c in CROPS}
    if TAIL_CARROT and day + CROPS['CARROT']['fyd'] + 1 <= 29 and day >= 25:
        _free_n = len([t for t in free if t not in CORE or CORE_OK]) + len(dying) + len(weeds)
        deficit['CARROT'] = max(deficit['CARROT'], _free_n)         # 0914p:季末空格全种萝卜
"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """MIDDAY_JOBS = os.environ.get('VX_MIDDAY_JOBS', '0') == '1'   # 日中买到就种/放(0914o)"""
new3 = """MIDDAY_JOBS = os.environ.get('VX_MIDDAY_JOBS', '0') == '1'   # 日中买到就种/放(0914o)
WATER_DAILY = os.environ.get('VX_WATER_DAILY', '0') == '1'   # 天天浇(0914p)
TAIL_CARROT = os.environ.get('VX_TAIL_CARROT', '0') == '1'   # 季末空格全种萝卜(0914p)"""
assert old3 in s; s = s.replace(old3, new3)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
