# 条件化计划器: vN22a.py -> vNH1.py。意图层最终形态(USER 0909 定的四步)。
#
# 第一性依据(intent/RESULT_0909f.md, 零输入基线实测):
#   商店排水 CV 40-50%(店有放回抽) => 固定作物配比数学上不可能最优
#   瓜排水恒 30(仅城中心)、化肥恒 0 —— 唯二确定量
#   店列表 d3 起完全可观测 => 外生随机性可在局内读出来
#   单店每 4 步吃 1 件(单品类 x2) = 6 件/天/实例;城中心 1 件/天(化肥除外)
#   首开 d3, 之后每 3 天 +1, d24 满 8
#
# 四步:
#   ① 盲开期 d0-3: 只押确定性资产(瓜) + 小麦(玩家刚需托底), 不押看店吃饭的作物
#   ② d3/6/12/24 开新店时读 town.unlocked_shops, 算【本局剩余天数】的真实排水
#   ③ 动态水位当硬约束: 该作物的可种格数 = wl_share x 剩余排水 / 每格剩余产量
#   ④ 释放的空地灌小麦(wheat_cap 抬到 room 上限)
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vNH1.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = ("'chain_lock': 0, 'chain_min': 0.0, "
     "'cond_plan': 0, 'wl_share': 0.5, 'wl_blind_day': 3, 'wl_future_k': 0.5}")
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

BLOCK = '''    # ================= 条件化计划器(USER 0909;依据 RESULT_0909f 零输入基线) =================
    if _P.get('cond_plan'):
        _SH = {'BAKERY': ('EGG', 'WHEAT'), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'),
               'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'), 'YARN_STORE': ('WOOL',),
               'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('CARROT',),
               'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'),
               'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY')}
        _shops = list((obs.get('town') or {}).get('unlocked_shops') or [])
        _rd = max(0, 29 - day)
        _nfut = max(0, min(8 - len(_shops), _rd // 3))

        def _drain_rem(_it):
            """本局剩余天数的真实排水: 已开店按实际构成, 未开的按均匀期望(且只服务剩余期的一半)。"""
            _cur = 0.0
            for _s in _shops:
                _p = _SH.get(_s)
                if _p and _it in _p:
                    _cur += (2.0 if len(_p) == 1 else 1.0) * 6.0
            _exp_new = sum((2.0 if len(_p) == 1 else 1.0) * 6.0
                           for _s, _p in _SH.items() if _it in _p) / 8.0
            _tot = _cur * _rd + _exp_new * _nfut * _rd * float(_P['wl_future_k'])
            if _it != 'FERTILIZER':
                _tot += _rd                      # 城中心 1 件/天
            return _tot

        # 现在种一格, 到局末还能产几件(引擎: ongoing 一生只产 max_yield 次)
        _yld = {'STRAWBERRY': 4.0 if _rd >= 10 else 0.0,
                'MELON': 5.0 if _rd >= 12 else 0.0,
                'TOMATO': 4.0 if _rd >= 8 else 0.0}
        _share = float(_P['wl_share'])
        for _c in ('STRAWBERRY', 'MELON', 'TOMATO'):
            if day < int(_P['wl_blind_day']) and _c != 'MELON':
                _cap = 0                          # ① 盲开期: 看店吃饭的作物一律不押
            elif _yld[_c] <= 0:
                _cap = 0                          # 剩余天数不够首产 => 种了也收不到
            else:
                _cap = int(_share * _drain_rem(_c) / _yld[_c])
            if _c == 'STRAWBERRY':
                PLAN['straw_cap'] = min(PLAN['straw_cap'], _cap)      # ③ 硬约束
            elif _c == 'MELON':
                PLAN['melon_cap'] = min(PLAN['melon_cap'], _cap)
            else:
                PLAN['tomato_n'] = min(PLAN['tomato_n'], _cap)
        PLAN['wheat_cap'] = max(PLAN['wheat_cap'], 60)                # ④ 释放的地灌小麦
'''

anchor = "    _straw_cap_eff = PLAN['straw_cap']"
assert s.count(anchor) == 1, 'anchor'
s = s.replace(anchor, BLOCK + anchor)
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
