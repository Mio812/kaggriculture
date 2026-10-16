# -*- coding: utf-8 -*-
# 0914y:VX_HERD_BY_SHOP=1 —— 人群主干(yhay81 路由器)的 d6 店序分支:前两家店里有 1 家毛线店 ⇒ 6 牛 11 羊 0 鹅;2 家 ⇒ 4 牛 14 羊 0 鹅;没有 ⇒ 计划原值(8 牛 6 羊 3 鹅)。
#   d6 起把计划表的畜群终值改写, 轨迹按原计划斜率缩放(羊 d8 起每天 +2~3 到位)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """    need_a = {k: max(0, min(int(p['buy_' + k]), int(PLAN[29][k])) - have_a[k]) for k in ANIMAL}
"""
new = """    if HERD_BY_SHOP and day >= 6 and not S.get('herd_variant_done'):
        _sh = list((obs.get('town') or {}).get('unlocked_shops') or [])[:2]
        _ny = _sh.count('YARN_STORE')
        if _ny >= 1:
            _final = {'COW': 4, 'SHEEP': 14, 'GOOSE': 0} if _ny >= 2 else {'COW': 6, 'SHEEP': 11, 'GOOSE': 0}
            _have = {k: have_a[k] for k in ANIMAL}
            for d2 in range(day, 30):
                for k in ANIMAL:
                    if k == 'SHEEP':
                        ramp = min(1.0, max(0.0, (d2 - 7) / 4.0))         # d8 起 4 天到位
                        v = max(_have[k], int(round(_have[k] + (_final[k] - _have[k]) * ramp)))
                    elif k == 'COW':
                        v = min(int(PLAN[d2][k]), _final[k]) if _final[k] >= _have[k] else _have[k]
                    else:
                        v = min(int(PLAN[d2][k]), _final[k])
                    PLAN[d2][k] = v
            for d2 in range(day, 30):
                for k in ANIMAL:
                    PLAN[d2]['buy_' + k] = max(PLAN[d2][k], PLAN[min(29, d2 + 1)][k])
        S['herd_variant_done'] = True
    need_a = {k: max(0, min(int(p['buy_' + k]), int(PLAN[29][k])) - have_a[k]) for k in ANIMAL}
"""
assert old in s; s = s.replace(old, new)
old2 = """SELLFIRST = os.environ.get('VX_SELLFIRST', '0') == '1'           # 先卖后买(0914x)"""
new2 = """SELLFIRST = os.environ.get('VX_SELLFIRST', '0') == '1'           # 先卖后买(0914x)
HERD_BY_SHOP = os.environ.get('VX_HERD_BY_SHOP', '0') == '1'     # d6 店序定畜群(0914y)"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
