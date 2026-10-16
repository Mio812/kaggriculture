# 动态选品(意图层第一版): vN22a.py -> vNG1.py
#
# 判据依据(0908 实测, 52 个顶尖席位 + 引擎精确价格公式):
#   小麦 实际 $39.5/件, 跨局 CV 0.06, 局内 +16%(库存常年在 I0 下方, 商店吃麦快于供麦)
#   草莓 实际 $91.4/件, 跨局 CV 0.62, 局内 −51%; 多卖 401 件草莓只值 $8.9k(起点价 $167!)
#   小麦即使对手倾销 2000 件也只跌到 $18.8(sqrt/log 形状压平) => 高流动性填充物
#
# 两个旋钮(都 0 => 与 vN22a 逐字节恒等):
#   crop_switch=1  plant 选项的价值改成【引擎精确的边际收入】: 逐件沿当前库存积分, 减种子成本
#   crop_switch=2  买种预算也按同一估值排序(否则种不了没买的种子, 两处会自相矛盾)
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vNG1.py'
s = io.open(SRC, encoding='utf-8').read()

# 0) 旋钮 + 每格产量常数(锚在 52 个顶尖席位的实测每格产量上, 可搜)
a = "'chain_lock': 0, 'chain_min': 0.0}"
b = ("'chain_lock': 0, 'chain_min': 0.0, 'crop_switch': 0, 'cs_norm': 0, 'cs_wheat_k': 3.5, 'cs_wheat_cyc': 5, "
     "'cs_melon_k': 6.7, 'cs_melon_cyc': 13, 'cs_straw_k': 1.0, 'cs_straw_itv': 2, "
     "'cs_tom_k': 1.0, 'cs_tom_itv': 1, 'cs_margin': 1.0, 'cs_last_day': 29}")
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

# 1) 动态估值函数(模块级, 紧跟 _price 之后)
a = "def _mv(fx, fy, tx, ty):"
DYN = '''
# ---- 动态选品: 一格从现在种下去, 到局末能卖出多少钱(引擎精确边际价, 逐件沿当前库存积分) ----
# 非 ongoing(麦/瓜/胡萝卜): 一轮 cyc 天出 k 件, 剩余天数够几轮就几轮, 收完格子空出来可再种
# ongoing(莓/番茄): 首产 fyd 天后每 itv 天出 k 件, 格子不空
_CS_SEED = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
def _cs_units(crop, day, _P):
    left = int(_P['cs_last_day']) - day
    if left <= 0: return 0.0, 0
    if crop == 'WHEAT':
        cyc = max(1, int(_P['cs_wheat_cyc'])); n = left // cyc
        return n * float(_P['cs_wheat_k']), n
    if crop == 'MELON':
        cyc = max(1, int(_P['cs_melon_cyc']))
        return (float(_P['cs_melon_k']), 1) if left >= cyc else (0.0, 0)
    if crop == 'STRAWBERRY':
        itv = max(1, int(_P['cs_straw_itv']))
        return (max(0, (left - 10) // itv + 1) * float(_P['cs_straw_k']), 1) if left >= 10 else (0.0, 0)
    if crop == 'TOMATO':
        itv = max(1, int(_P['cs_tom_itv']))
        return (max(0, (left - 8) // itv + 1) * float(_P['cs_tom_k']), 1) if left >= 8 else (0.0, 0)
    return 0.0, 0
def _cs_value(crop, day, mkinv, _P):
    """一格净收入 = 件数 x 边际均价 − 种子成本 x 轮数。"""
    u, ncyc = _cs_units(crop, day, _P)
    if u <= 0: return 0.0
    n = int(round(u))
    inv = float(mkinv.get(crop, 10000))
    st = max(1, n // 6)
    ps = [_price(crop, inv + k) for k in range(0, max(1, n), st)]
    return float(_P['cs_margin']) * u * (sum(ps) / len(ps)) - _CS_SEED[crop] * max(1, ncyc)

'''
assert s.count(a) == 1, 'dyn-anchor'
s = s.replace(a, DYN + a)

# 2) plant 选项价值 -> 动态
a = """        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat']), ('TOMATO', _P['plant_tomato_v'])):"""
b = """        _CSV = None
        if _P.get('crop_switch'):
            _CSV = {c_: max(0.0, _cs_value(c_, day, mkinv, _P)) for c_ in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')}
            # ⛔ 只改【排序】不改【尺度】: 动态值早期 964-1715 vs 固定 366/450/105/300, 直接用等于把
            #    「种植」相对「浇水/喂养」整体放大 3.5x -> 劳动被抽走(与挖草那次同一个死法)。
            _fx = (_V['plant_straw'], _V['plant_melon'], _V['plant_wheat'], _P['plant_tomato_v'])
            _cn = int(_P.get('cs_norm', 0) or 0)
            if _cn:
                _mx = max(_CSV.values())
                if _mx > 1e-9:
                    _sc = (max(_fx) / _mx) if _cn == 1 else (sum(_fx) / max(1e-9, sum(_CSV.values())))
                    _CSV = {k_: v_ * _sc for k_, v_ in _CSV.items()}
        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat']), ('TOMATO', _P['plant_tomato_v'])):
            if _CSV is not None: base = _CSV[crop]"""
assert s.count(a) == 1, 'plantopt'
s = s.replace(a, b)

# 3) 买种预算: crop_switch>=2 时, 草莓/瓜只有在估值不低于小麦时才先吃 room
a = "    if _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):"
b = """    _cs_ok = {}
    if int(_P.get('crop_switch', 0)) >= 2:
        _cs_w = _cs_value('WHEAT', day, mkinv, _P)
        for c_ in ('STRAWBERRY', 'MELON', 'TOMATO'):
            _cs_ok[c_] = _cs_value(c_, day, mkinv, _P) >= _cs_w      # 低于麦就把 room 让给麦
    if _cs_ok.get('STRAWBERRY', True) and _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):"""
assert s.count(a) == 1, 'buy-straw'
s = s.replace(a, b)

a = "    if PLAN['tomato_active']:\n        k = min(PLAN['tomato_n'], room)"
b = "    if PLAN['tomato_active'] and _cs_ok.get('TOMATO', True):\n        k = min(PLAN['tomato_n'], room)"
assert s.count(a) == 1, 'buy-tom'
s = s.replace(a, b)

a = "    mel_have = n_melon + seeds.get('MELON', 0)\n"
b = "    mel_have = n_melon + seeds.get('MELON', 0) if _cs_ok.get('MELON', True) else 10 ** 6\n"
assert s.count(a) == 1, 'buy-melon'
s = s.replace(a, b)

# 4) 小麦不再被 wheat_cap 卡死: crop_switch>=2 时上限 = 可用空地
a = "    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:"
b = """    if int(_P.get('crop_switch', 0)) >= 2:
        _wcap = max(_wcap, n_wheat + room)      # 麦是填充物: 有空地就买得起($10/袋)
    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:"""
assert s.count(a) == 1, 'wcap'
s = s.replace(a, b)

ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
