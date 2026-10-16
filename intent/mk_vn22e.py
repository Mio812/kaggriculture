# -*- coding: utf-8 -*-
# vN22e = vN22c + 【悬崖品抢先出货】。一次一个变量。
#
# 依据(RESULT_0909i + opp_feedback.py 的反直觉发现):
#   悬崖品(瓜190/羊毛238/奶319/莓442 = 双方合计整局容量)的价格对稀缺【凸】。
#   atl132 那局: vN22c 让对手少养了一只羊(11->10) => 羊毛市场没被灌满 => 羊毛价 $28.8 -> $243
#   => 对手羊毛收入涨了 8 倍。**减少对手产量反而让它更赚钱。**
#   ⇒ 悬崖品不是共享的池子, 是【赛跑】: 先卖的人吃掉 $200+ 的头几十件, 之后对谁都是 $1。
#   ⇒ 现行 _rollout_qty/_hold 的「等价格回来再卖」对悬崖品是反的 —— 等于把高价让给对手。
#
# 改动: 悬崖品跳过持有逻辑, 有货即出。稳健品(麦/蛋/萝卜/番茄)不动(它们压不崩, 持有仍然合理)。
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22c.py'
DST = '/home/mio/kaggriculture/dev/vN22e.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = "'chain_lock': 0, 'chain_min': 0.0, 'cliff_rush': 0}"
assert s.count(a) == 1
s = s.replace(a, b)

anchor = """        if _sell_now:
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):
                if _P['sell_roll_mode']:"""
new = """        # 悬崖品(引擎曲线实测: 超供 +160/+60/+80/+65 件即到 $1 地板)是赛跑不是共享池:
        # 先出货的人拿走 $200+ 的头几十件, 之后对双方都是 $1。持有 = 把高价让给对手。
        _CLIFF = ('MELON', 'WOOL', 'MILK', 'STRAWBERRY')
        if _sell_now:
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):
                if _P['cliff_rush'] and it in _CLIFF:
                    sell_all(it); continue
                if _P['sell_roll_mode']:"""
assert s.count(anchor) == 1, 'sell anchor'
s = s.replace(anchor, new, 1)
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
import importlib.util as ilu
sp = ilu.spec_from_file_location('e', DST); m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
assert m._P['cliff_rush'] == 0
print('自检: cliff_rush 默认 0 (构造上恒等 vN22c) OK')
