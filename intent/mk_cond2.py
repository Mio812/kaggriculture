# 边际速率均衡计划器: vN22a.py -> vNH2.py。条件化计划的正确形态(USER 0909 定的三步)。
#
# ⛔ 上一版(vNH1 硬水位熔断)错在哪: 把排水水位当【产量上限】。实测:
#   甜瓜超水位 2.7x 时实现价仍 $184(基准价 74%), 每工时 $31.8;
#   小麦即使涨到 $39.5(基准价 158%), 每工时也只有 $8.7。
#   => 硬熔断甜瓜 = 放着时薪 30 的活不干去干时薪 8 的。三个 share 全负(−4,205 ~ −6,888)。
#   **水位决定价格衰减曲线的起点与坡度, 不决定产能的终点。**
#
# 本版三步:
#   ① 动态价格预测: 用【实时市场库存】(它已经包含排水与对手供给的全部历史结果)
#      + 排水前瞻(我们新增的产量有多少会在季末前被吃掉) => 再多种一格面临的预期实现价
#   ② 劳动价值转换: 预期价 x 实测几何常数(件/工时: 麦 0.221 / 瓜 0.173 / 番茄 0.141 / 莓 0.139 / 萝卜 0.233)
#   ③ 降级填充: 只要该作物边际 $/工时 > 小麦的, 就继续给它分配格子;跌破才把剩余格子倒给次优/小麦
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vNH2.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = ("'chain_lock': 0, 'chain_min': 0.0, "
     "'mre_plan': 0, 'mre_margin': 1.0, 'mre_future_k': 0.5}")
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

BLOCK = '''    # ============ 边际速率均衡(USER 0909;依据 RESULT_0909e/f 的实测常数) ============
    if _P.get('mre_plan'):
        _SH2 = {'BAKERY': ('EGG', 'WHEAT'), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'),
                'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'), 'YARN_STORE': ('WOOL',),
                'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('CARROT',),
                'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'),
                'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY')}
        # 件/工时(含移动摊销, lifecycle_cost.py 实测) 与 每格总产(引擎 max_yield 约束)
        _UPH = {'WHEAT': 0.221, 'MELON': 0.173, 'TOMATO': 0.141, 'STRAWBERRY': 0.139, 'CARROT': 0.233}
        _UPT = {'WHEAT': 3.20, 'MELON': 4.93, 'TOMATO': 4.57, 'STRAWBERRY': 6.34, 'CARROT': 3.00}
        _FYD = {'WHEAT': 4, 'MELON': 12, 'TOMATO': 8, 'STRAWBERRY': 10, 'CARROT': 3}
        _shops2 = list((obs.get('town') or {}).get('unlocked_shops') or [])
        _rd2 = max(0, 29 - day)
        _nf2 = max(0, min(8 - len(_shops2), _rd2 // 3))

        def _drain2(_it):
            _c0 = 0.0
            for _s in _shops2:
                _p = _SH2.get(_s)
                if _p and _it in _p:
                    _c0 += (2.0 if len(_p) == 1 else 1.0) * 6.0
            _en = sum((2.0 if len(_p) == 1 else 1.0) * 6.0 for _s, _p in _SH2.items() if _it in _p) / 8.0
            return _c0 * _rd2 + _en * _nf2 * _rd2 * float(_P['mre_future_k']) + (_rd2 if _it != 'FERTILIZER' else 0.0)

        # ① 小麦的边际速率 = 门槛(它是填缝作物, 库存常年在 I0 下方, 价格稳)
        _rate_w = _price('WHEAT', mkinv.get('WHEAT', 10000)) * _UPH['WHEAT']
        for _c in ('MELON', 'STRAWBERRY', 'TOMATO'):
            if _rd2 < _FYD[_c]:
                _capc = 0                         # 剩余天数不够首产
            else:
                # ③ 二分找出「边际 $/工时 跌到小麦门槛」时我方还能再产多少件
                _inv0 = float(mkinv.get(_c, 10000))
                _dr = _drain2(_c)
                _lo, _hi = 0.0, 1200.0
                _thr = _rate_w * float(_P['mre_margin']) / _UPH[_c]     # 该作物的临界价
                if _price(_c, _inv0) < _thr:
                    _capc = 0                     # 现价已低于门槛 => 一格都不该种
                else:
                    for _ in range(24):
                        _m = (_lo + _hi) / 2.0
                        # 前瞻: 新增 _m 件里有 _dr 件会被商店吃掉, 只有超出部分推高库存
                        if _price(_c, _inv0 + max(0.0, _m - _dr)) >= _thr:
                            _lo = _m
                        else:
                            _hi = _m
                    _capc = int(_lo / max(1e-6, _UPT[_c]))
            if _c == 'MELON':
                PLAN['melon_cap'] = min(PLAN['melon_cap'], _capc)
            elif _c == 'STRAWBERRY':
                PLAN['straw_cap'] = min(PLAN['straw_cap'], _capc)
            else:
                PLAN['tomato_n'] = min(PLAN['tomato_n'], _capc)
        PLAN['wheat_cap'] = max(PLAN['wheat_cap'], 60)     # 释放的地全灌小麦
'''

anchor = "    _straw_cap_eff = PLAN['straw_cap']"
assert s.count(anchor) == 1, 'anchor'
s = s.replace(anchor, BLOCK + anchor)
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
