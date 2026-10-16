# -*- coding: utf-8 -*-
# 0928 h51t = h50 + 收官番茄块(镜像局小技巧, 学自队 16912988 真局 114458027:d18 h1 买东南角 + 10 番茄种, d26-29 卖 80 个, 最后 3 天 +1.4 万反超)。
#   复用包内已有的东南角附属地块(_se_block, 原为 d12 瓜 15 格且关闭):改为 TOMATO / d18 / 10 格;加两个开关:
#   ① 到第 18 天已开的店里 披萨店 + 农贸市场 ≥ SE_MIN_PF(番茄需求大才做;0914 实测条件不足时 −1~3k)② 底盘原生路线在今天之后自己要买地 ⇒ 不做(不抢东南角)。
#   用法: python tools/patch_tomato_block.py <in.py(h50)> <out.py> [MIN_PF=2]
import sys, io
src, dst = sys.argv[1], sys.argv[2]
minpf = int(sys.argv[3]) if len(sys.argv) > 3 else 2
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("SEBLOCK = False\nSE_DAY = 12; SE_CROP = 'MELON'; SE_TILES = 15\n",
    "SEBLOCK = True; SE_MIN_PF = %d                                          # 0928 h51t: 收官番茄块\nSE_DAY = 18; SE_CROP = 'TOMATO'; SE_TILES = 10\n" % minpf)
rep("            if day != SE_DAY or hour > 6: return A\n",
    "            if day != SE_DAY or hour > 6: return A\n"
    "            _shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])\n"
    "            if sum(1 for _x in _shops if _x in ('PIZZA_SHOP', 'FARMERS_MARKET')) < SE_MIN_PF: S['phase'] = 'done'; return A   # 0928: 番茄需求不足不做\n"
    "            if tape and any(o and o[0] == 'BUY_LAND' for a in tape[day * 24:] for o in (a.get('market') or [])): S['phase'] = 'done'; return A   # 0928: 底盘自己要买地 ⇒ 不抢\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| MIN_PF', minpf)
