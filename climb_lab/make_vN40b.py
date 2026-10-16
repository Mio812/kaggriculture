# -*- coding: utf-8 -*-
"""dev/vN40b.py = dev/vN40a.py + 计划种植前置(plan_prepass).

动机(climb_lab 实测): 计划对 herd/hands 保真 0.000(采购队列直接执行), 对作物欠交
  plant WHEAT +2.80/日(其中 +seed 只有 +0.26 ⇒ 种子在手却没种下 = 拍卖没赢)。
  pv_plant 1/2/4/8 扫描后欠交 2.80/2.24/2.34/2.71 —— 抬价买不到权力。
本补丁让「当日作物目标未达」的种植像采购一样绕过每小时拍卖(仿 chain_first 前置段)。
默认 plan_prepass=0 ⇒ 与 vN40a 逐字节同行为(且 plan_file 为空时 = vN22a)。
"""
import hashlib, os, re, sys

SRC = '/home/mio/kaggriculture/dev/vN40a.py'
DST = '/home/mio/kaggriculture/dev/vN40b.py'

BLOCK = '''    # ---- 计划种植前置(plan_prepass): 让计划驱动的种植像采购一样直接下令, 绕过每小时拍卖 ----
    #   为什么: herd/hands 由采购队列决定 => 跟踪保真 0.000; 种植是任务估值, 必须在拍卖里赢
    #   => 麦每天欠交 ~2.8 块(种子在手, 只是没抢到人手)。抬 pv_plant 不管用(1/2/4/8 扫描平坦)。
    #   规则: 当日某作物【存量目标】未达 & 仓里有种 & 有空地 & 单位在半径 plan_prepass_r 内
    #        => 直接把它派去种(每小时最多 plan_prepass_n 个单位; 0 = 不限)。
    if TP is not None and _P['plan_prepass'] and hour <= 20:
        _ppr = int(_P['plan_prepass_r']); _ppn = int(_P['plan_prepass_n']) or n_units; _ppd = 0
        for ui in range(n_units):
            if _ppd >= _ppn: break
            if ops[ui] is not None: continue
            u = units[ui]; _pc = []
            for _cr in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO'):
                if pools['PLANT_' + _cr] <= 0: continue
                _have = _NCROP.get(_cr, 0) + (_PL0[_cr] - pools['PLANT_' + _cr])
                _gap = TP['plant'][_cr] + _slk - _have
                if _gap <= 0: continue
                _cf = [c for c in crop_free if c not in claimed and dist(u, c) <= _ppr]
                if not _cf: continue
                _tt = min(_cf, key=lambda c: dist(u, c))
                _pc.append((-_gap, dist(u, _tt), _cr, _tt))
            if not _pc: continue
            _pc.sort(); _cr, _tt = _pc[0][2], _pc[0][3]
            claimed.add(_tt); pools['PLANT_' + _cr] -= 1
            _m = _mv(u[0], u[1], _tt[0], _tt[1])
            ops[ui] = [_m] if _m else ['PLANT', _cr]
            _LAST[ui] = ('PLANT', _tt); free_units.discard(ui); _ppd += 1
'''

def main():
    s = open(SRC, encoding='utf-8').read()
    # 1) 新旋钮(默认全关 => 恒等)
    old_tail = "'plan_sell_cap': 0, 'plan_hands_mode': 1}"
    assert s.count(old_tail) == 1, 'knob anchor'
    s = s.replace(old_tail, "'plan_sell_cap': 0, 'plan_hands_mode': 1, "
                            "'plan_prepass': 0, 'plan_prepass_r': 0, 'plan_prepass_n': 0}")
    # 2) 前置段插在拍卖轮之前
    anchor = "    for _round in range(n_units):\n        best = None\n"
    assert s.count(anchor) == 1, 'auction anchor %d' % s.count(anchor)
    s = s.replace(anchor, BLOCK + anchor)
    # 3) 头注释
    s = s.replace('# vN40a: vN22a + ', '# vN40b: vN40a + 计划种植前置(plan_prepass, 默认关 => 恒等于 vN40a)。\n# vN40a: vN22a + ', 1)
    open(DST, 'w', encoding='utf-8').write(s)
    print('wrote %s  md5=%s  (%d lines)' % (DST, hashlib.md5(s.encode('utf-8')).hexdigest()[:12], s.count('\n') + 1))

main()
