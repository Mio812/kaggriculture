# -*- coding: utf-8 -*-
# vN22f = vN22c + 【定向压制】(USER 0909: "这是个双人博弈的游戏, 我们一直当作单人优化")
#
# 依据链(全部当天实测, 见 RESULT_0909i / RESULT_0909j):
#   ① 市场是悬崖: 羊毛/奶/莓/瓜 超供 +60/+80/+65/+160 件价格即到 $1(引擎 market_price 闭式曲线)
#   ② 超出悬崖的产量对【自己】只值 $1/件(羊毛第 60 件后 142 件共赚 $142),
#      但把【对手】同品类收入一起归零 —— atl132 那局这笔 denial ≈ $20,000
#   ③ 砍掉那些"亏本"产量 = −17.6pp(p=0.0005) ⇒ 它们不是收入, 是武器
#   ④ vN22c 的 +19.1pp 全部来自压制: 我方钱 −3,038 而对手钱 −8,982
#   ⑤ 配比轴五次失败的共同点 = 按【我方收益】选品(换成压不崩的小麦 = 单方面解除武装);
#      按【对手命门】选品一次都没试过
#   ⑥ 现成的两条对手通道是【躲避式】的(对手供给多 ⇒ 我少卖/少估值), 实测 −15.2pp / −4.3pp
#
# 本版做反向: 对手在哪个悬崖品上产能最集中、且该品离悬崖最近 ⇒ 优先超供那个品类。
#   目标 = argmax_it  (对手可见日产 it) / (还差几件把 it 砸穿)
# 只用【棋盘直读】的量(对手 shed 在 private 里, 不可见), 无推断、无滞后、不受地板致盲。
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22c.py'
DST = '/home/mio/kaggriculture/dev/vN22f.py'
s = io.open(SRC, encoding='utf-8').read()

# --- 1) 旋钮 ---
a = "'chain_lock': 0, 'chain_min': 0.0}"
b = "'chain_lock': 0, 'chain_min': 0.0, 'denial_k': 0.0, 'denial_day': 6}"
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

# --- 2) _scan 补对手瓜格(悬崖最窄的一个品类, 原扫描只数了草莓) ---
a2 = "    opp_cnt = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0}\n    opp_straw = 0\n"
b2 = "    opp_cnt = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0}\n    opp_straw = 0\n    opp_melon = 0\n"
assert s.count(a2) == 1, 'scan init'
s = s.replace(a2, b2)

a3 = ("                    if t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': opp_straw += 1\n")
b3 = ("                    if t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': opp_straw += 1\n"
      "                    if t.get('kind') == 'PLANT' and t.get('crop') == 'MELON': opp_melon += 1\n")
assert s.count(a3) == 1, 'scan straw'
s = s.replace(a3, b3)

a4 = "'opp_cnt': opp_cnt, 'opp_straw': opp_straw, 'opp_hands': opp_hands, 'opp_money': opp_money,"
b4 = ("'opp_cnt': opp_cnt, 'opp_straw': opp_straw, 'opp_melon': opp_melon, "
      "'opp_hands': opp_hands, 'opp_money': opp_money,")
assert s.count(a4) == 1, 'scan dict'
s = s.replace(a4, b4)

a5 = "            'straw': scan['opp_straw'], 'hands': scan['opp_hands'], 'money': scan['opp_money'],"
b5 = ("            'straw': scan['opp_straw'], 'melon': scan.get('opp_melon', 0), "
      "'hands': scan['opp_hands'], 'money': scan['opp_money'],")
assert s.count(a5) == 1, 'ctx opp'
s = s.replace(a5, b5)

# --- 3) 定向压制块: 插在 plan() 的 return 之前(capw/straw_cap/melon_cap/opp/ctx 都在作用域里) ---
BLOCK = '''    # ================= 定向压制(双人博弈, 不是单人产能最优化) =================
    # 目标 = argmax_品类  (对手可见日产) / (还差几件把该品砸到 $1)
    # 只读对手【棋盘】: 他的 shed 在 private 里不可见, 但畜群/作物格全程可见, 且不受 $1 地板致盲。
    if _P['denial_k'] > 0 and day >= int(_P['denial_day']):
        _CQ = {'WOOL': 60.0, 'MILK': 80.0, 'STRAWBERRY': 65.0, 'MELON': 160.0}   # 引擎曲线: 超供多少件到 $1
        _YD = {'WOOL': 4.0 / 3, 'MILK': 1.5, 'STRAWBERRY': 0.8, 'MELON': 0.5}    # 每头/每格日产
        _ON = {'WOOL': opp.get('sheep', 0), 'MILK': opp.get('cow', 0),
               'STRAWBERRY': opp.get('straw', 0), 'MELON': opp.get('melon', 0)}
        _minv = (ctx.get('market') or {}).get('inventory') or {}
        _tgt, _tv = None, 0.0
        for _it in _CQ:
            _over = float(_minv.get(_it, 10000)) - 10000.0
            _left = max(1.0, _CQ[_it] - _over)          # 还差几件砸穿; 已砸穿则 _left=1 => 压力最大, 保持钉住
            _v = float(_ON[_it]) * _YD[_it] / _left
            if _v > _tv: _tv, _tgt = _v, _it
        _k = float(_P['denial_k'])
        if _tgt == 'WOOL':
            capw['SHEEP'] = int(round(capw['SHEEP'] * _k))
            tot_now = max(tot_now, capw['COW'] + capw['SHEEP'] + capw['GOOSE'])
        elif _tgt == 'MILK':
            capw['COW'] = int(round(capw['COW'] * _k))
            tot_now = max(tot_now, capw['COW'] + capw['SHEEP'] + capw['GOOSE'])
        elif _tgt == 'STRAWBERRY':
            straw_cap = int(round(straw_cap * _k))
        elif _tgt == 'MELON':
            melon_cap = int(round(melon_cap * _k))
'''
anchor = """    return {
        'capw': capw, 'tot_now': tot_now, 'hands_top': hands_top,"""
assert s.count(anchor) == 1, 'return anchor'
s = s.replace(anchor, BLOCK + anchor, 1)

ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
import importlib.util as ilu
sp = ilu.spec_from_file_location('f', DST); m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
assert m._P['denial_k'] == 0.0
print('自检: denial_k 默认 0.0 (构造上恒等 vN22c) OK')
