# 物理占用率修法(执行层单变量): vN22a.py -> vNF1.py
#
# 靶子(0908 从 52 个顶尖席位量出):
#   空地 d12/16/20 我们 9/4/4 vs 顶尖 3/1/1;杂草 d25/28 我们 11/21 vs 顶尖 1/1
#   => 同样三个象限, 他们任何时刻多 10-20 块在产的地。
#
# 两个独立旋钮(都默认 0 => 与 vN22a 逐字节恒等):
#   seed_ahead=1  把「即将空出的格」计入买种预算 room。原 room = 空地 − 棚位预留 − 已有种子,
#                 结构上永不囤种 => 地一空手上没种子(补种延迟 17.8h vs 顶尖 2.9h)。
#                 即将空出 = 非 ongoing 作物中已可收的(麦/瓜/胡萝卜, 收完格子空) + 已过寿命的 + 现有杂草。
#                 (原有 wheat_seed_ahead 只管小麦且默认关, 这里推广到全作物。)
#   weed_urgent=1 占用率低于 occ_target 时, 杂草上的 DIG 估值改为「解锁的剩余格天价值」
#                 = weed_k x 剩余天数 (weed_k=20 => d20 时 160, 与 FEED 172 同量级; 原值 _V['dig']=8.24 抢不到工)
import io, hashlib, ast

import sys as _s
SRC = _s.argv[1] if len(_s.argv)>1 else '/home/mio/kaggriculture/dev/vN22a.py'
DST = _s.argv[2] if len(_s.argv)>2 else '/home/mio/kaggriculture/dev/vNF1.py'
s = io.open(SRC, encoding='utf-8').read()

# 0) 旋钮
a = ("'chain_lock': 0, 'chain_min': 0.0}" if 'crop_switch' not in s else "'cs_last_day': 29}")
b = (a[:-1] + ", "
     "'seed_ahead': 0, 'weed_urgent': 0, 'occ_target': 0.90, 'weed_k': 20.0, 'weed_last_day': 28}")
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

# 1) room: 计入即将空出的格
a = "    room = max(0, len([c for c in frees if c not in SHED]) - _R_m - sum(seeds.values()))"
b = """    _soon = 0
    if _P.get('seed_ahead'):
        # 即将空出的格: 非 ongoing 作物已可收(收完格空) + 已过寿命(要变草) + 现有杂草
        _ONG = ('STRAWBERRY', 'TOMATO')          # 引擎 CROPS.ongoing=True: 收了不空
        _stp0 = day * 24 + hour
        for (_x0, _y0) in crops_harvest:
            _t0 = tiles[_y0][_x0]
            if isinstance(_t0, dict) and _t0.get('crop') not in _ONG:
                _soon += 1
        for _row0 in tiles:
            for _t0 in _row0:
                if isinstance(_t0, dict) and _t0.get('kind') == 'PLANT':
                    _ml0 = _t0.get('max_lifespan_step', -1)
                    if _ml0 is not None and _ml0 > 0 and _stp0 >= _ml0:   # ⛔ -1 = 永不过期
                        _soon += 1
        _soon += len(weeds)
    room = max(0, len([c for c in frees if c not in SHED])
                + (_soon if int(_P.get('seed_ahead', 0)) == 1 else 0)
                - _R_m - sum(seeds.values()))"""
assert s.count(a) == 1, 'room'
s = s.replace(a, b)

# 2) 杂草 DIG: 占用率低于目标时按「解锁的格天价值」估
a = "                elif k == 'WEED':\n                    T('DIG', (x, y), ['DIG'], _V['dig'])"
b = """                elif k == 'WEED':
                    _dv = _V['dig']
                    if _P.get('weed_urgent') and _OCC[0] < _P['occ_target']:
                        _dv = max(_dv, _P['weed_k'] * max(0.0, _P['weed_last_day'] - day))
                    T('DIG', (x, y), ['DIG'], _dv)"""
assert s.count(a) == 1, 'dig'
s = s.replace(a, b)

# 3) 占用率(在 tasks 发射之前算一次): 在产格 / 可用格
a = "    late = _P['late_k'] if hour >= 18 else 1.0\n"
b = """    _OCC = [1.0]
    if _P.get('weed_urgent'):
        _act0 = _idle0 = 0
        for _row0 in tiles:
            for _t0 in _row0:
                if _t0 is None:
                    _idle0 += 1
                elif isinstance(_t0, dict):
                    _k0 = _t0.get('kind')
                    if _k0 == 'WEED':
                        _idle0 += 1
                    elif _k0 == 'PLANT' or (_k0 in ('PASTURE', 'COOP') and _t0.get('animal')):
                        _act0 += 1
        _idle0 -= sum(1 for c in SHED if tiles[c[1]][c[0]] is None)   # 仓格不算空地
        _OCC[0] = _act0 / float(max(1, _act0 + max(0, _idle0)))
    late = _P['late_k'] if hour >= 18 else 1.0
"""
assert s.count(a) == 1, 'occ'
s = s.replace(a, b)

a = "    _ahead = sum(1 for (x_, y_) in crops_harvest if isinstance(tiles[y_][x_], dict) and tiles[y_][x_].get('crop') == 'WHEAT') if _P['wheat_seed_ahead'] else 0"
b = "    _ahead = sum(1 for (x_, y_) in crops_harvest if isinstance(tiles[y_][x_], dict) and tiles[y_][x_].get('crop') == 'WHEAT') if _P['wheat_seed_ahead'] else 0\n    if int(_P.get('seed_ahead', 0)) == 2:\n        _ahead += _soon        # 定向: 即将空出的格全部按【小麦】囤种($10/袋, 4-5 天一轮的填充物)"
assert s.count(a) == 1, 'ahead'
s = s.replace(a, b)

ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
