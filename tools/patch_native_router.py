# -*- coding: utf-8 -*-
# 0928 h51n = h50 + 非镜像局也交给底盘原生路由(第 144 步一律上锁, 216/288/360 不因失镜像解锁)。
#   依据:0928 解剖 5 局大负(对开局买动物的非镜像对手, d12 领先 3-9k 后 d15-21 被反超 1-2.8 万)全是判断层换语料续带(10000+)的局。
#   用法: python tools/patch_native_router.py <in.py(h50)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("            if mir and lead >= MLOCK_LEAD: _state['mlock'] = True; _state['mlock_prov'] = True\n",
    "            if True: _state['mlock'] = True; _state['mlock_prov'] = True   # 0928 h51n: 非镜像局也走原生路由\n")
rep("            nd, lead = _mlock_diff(obs); mir = nd <= MLOCK_TOL\n",
    "            nd, lead = _mlock_diff(obs); mir = True   # 0928 h51n: 不因失镜像解锁\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
