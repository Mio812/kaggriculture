# -*- coding: utf-8 -*-
# 0927 底盘快速换代(截止前每天跟底盘):对已含全部我方层的包(h44 / h46 系)只替换内嵌底盘 _V43_SRC(我方底盘 + 第一影子同源),
#   其余层不动;先检查新底盘是否仍有我方层依赖的钩子, 缺了就报出来(缺 _S738_LOOK / _v44y_factor_margin 等时对应层静默失效)。
#   用法: python tools/swap_blob_only.py <in.py> <out.py> <新底盘 main.py>
import sys, io, re, zlib, base64
src, dst, chs = sys.argv[1], sys.argv[2], sys.argv[3]
s = io.open(src, encoding='utf-8').read(); new = io.open(chs, encoding='utf-8').read()
compile(new, 'chassis', 'exec')
HOOKS = ['_IMPL', '_CXD_MODELS', '_v44y_factor_margin', '_S738_LOOK', '_S809_LOOK', '_V92_TABLE', '_V93_ROUTE_BY_RIVAL', '_RACE_STATE', '_OPEN_UNITS']
miss = [h for h in HOOKS if not re.search(r'\b%s\b' % h, new)]
print('钩子缺失:', miss or '无')
blob = base64.b64encode(zlib.compress(new.encode('utf-8'), 9)).decode('ascii')
m = re.search(r"^_V43_SRC = '[^']*'", s, re.M); assert m, 'no _V43_SRC'
s = s[:m.start()] + "_V43_SRC = '" + blob + "'" + s[m.end():]
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('swapped', src, '->', dst, '| 新底盘', len(new), 'B → blob', len(blob), 'B')
