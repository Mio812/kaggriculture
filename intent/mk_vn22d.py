# -*- coding: utf-8 -*-
# vN22d = vN22c + 【边际实现价】替换挂牌价。一次一个变量。
#
# 依据 intent/RESULT_0909i.md(atl132 解剖 + 引擎价格曲线):
#   悬崖品 瓜/羊毛/奶/莓 超供 +160/+60/+80/+65 件价格就砸到 $1;
#   整局(双方合计)容量只有 190/238/319/442 件, 而我方一家在 atl132 那局就吃掉 47%/85%/65%/56%。
#   现行估值走 px() = max(现价, 24h均价) —— 【最乐观】的读法, 对悬崖完全无感
#   => agent 把自己的主力出口开进砖墙, 还在继续种、继续收、继续卖。
#
# 修法: 估值参考价改成「我方(含对手可见供给)即将投放的那批货沿引擎曲线的平均实现价」
#       = 曲线下面积 / 件数, 而不是挂牌价(乐观上界)也不是区间终点价(px_forecast, 悲观下界)。
#
# ⚠️ 尺度陷阱(memory/intent-layer-plan-gap 与 0908 实测): 改估值时如果同时改了【排序】与【尺度】,
#    会把工时从浇水/喂料等固定估值任务上抽走, 归因不出来。故设三档:
#       px_marg=0 关(构造上恒等 vN22c) / =1 裸边际价(排序+尺度都变) / =2 边际价整体回缩到原尺度(只变排序)
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22c.py'
DST = '/home/mio/kaggriculture/dev/vN22d.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = "'chain_lock': 0, 'chain_min': 0.0, 'px_marg': 0}"
assert s.count(a) == 1, 'knob anchor'
s = s.replace(a, b)

anchor = ("    def px(it, d):\n"
          "        if _P['px_forecast']: return max(1.0, px_forecast(it, d))")
assert s.count(anchor) == 1, 'px anchor'

BLOCK = '''    def px_marg(it, d):
        """边际实现价 = 沿引擎价格曲线对【即将投放的那批货】取平均(面积/件数)。
        起点 = 现库存 − 视野内城镇排水;件数 = 视野内我方+对手的可见供给。
        依据 RESULT_0909i: 悬崖品超供 60-160 件价格即到 $1, 挂牌价对此完全无感。"""
        inv_now = float(mkinv.get(it, 10000))
        h = float(_P['px_horizon'])
        start = max(0.0, inv_now - float(_DEM.get(it, 1)) * h)
        q = float(_SUP.get(it, 0.0)) * h
        if q < 1.0:
            return float(_price(it, int(start)))
        n = min(24, max(2, int(q)))                      # 至多 24 个采样点, 保住单步延迟
        tot = 0.0
        for k in range(n):
            tot += _price(it, int(start + q * k / n))
        return tot / n
    _PXS = [1.0]
    if _P['px_marg'] == 2:
        # 只换排序不换尺度: 按「九品类挂牌价之和 / 边际价之和」整体回缩
        _sa = _sb = 0.0
        for _it9 in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER'):
            _sa += float(mkpx.get(_it9, 1.0)); _sb += px_marg(_it9, 1)
        _PXS[0] = _sa / max(1e-9, _sb)
'''
s = s.replace(anchor, BLOCK + anchor, 1)

# 在 px() 里最前面接管
hook = ("    def px(it, d):\n"
        "        if _P['px_forecast']: return max(1.0, px_forecast(it, d))")
new_hook = ("    def px(it, d):\n"
            "        if _P['px_marg']: return max(1.0, px_marg(it, d) * _PXS[0])\n"
            "        if _P['px_forecast']: return max(1.0, px_forecast(it, d))")
assert s.count(hook) == 1
s = s.replace(hook, new_hook, 1)

ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))

# 自检 1: px_marg=0 必须与 vN22c 逐字节等价行为(构造上 —— 新代码全在 if 里)
import importlib.util as ilu
sp = ilu.spec_from_file_location('d', DST); m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
print('自检: px_marg 默认 = %r (必须 0)' % m._P['px_marg'])
assert m._P['px_marg'] == 0
