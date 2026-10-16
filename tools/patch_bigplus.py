# -*- coding: utf-8 -*-
# 0927 h48 = h47 + 大前瞻档扩成「卖单时机三件套」:藏牌测试发现 48/47 + s809 报价门槛 50→20 + 去掉首单品种保护 的改版把 h47 打成 7/1/24
#   (同前瞻下, 门槛更低、不保护的一方卖得更早更多)。做法:内嵌底盘源码里把两处字面量改成全局变量(默认值 = 原版, 影子副本行为不变),
#   自适应前瞻开关同时切 (前瞻, s809 门槛, 保护)。用法: python tools/patch_bigplus.py <in.py(h47)> <out.py> <BIG 门槛> <BIG 保护 0/1>
import sys, io, re, zlib, base64
src, dst, minpx, prot = sys.argv[1], sys.argv[2], int(sys.argv[3]), bool(int(sys.argv[4]))
s = io.open(src, encoding='utf-8').read()
m = re.search(r"^_V43_SRC = '([^']*)'", s, re.M); assert m
ch = zlib.decompress(base64.b64decode(m.group(1))).decode('utf-8')
def crep(a, b, n):
    global ch
    assert ch.count(a) == n, ('底盘匹配数', ch.count(a), a[:80]); ch = ch.replace(a, b)
crep("        if item in picked or int(prices.get(item,0))<50:continue\n", "        if item in picked or int(prices.get(item,0))<_S809_MINPX:continue\n", 1)
crep("    plan=[x for x in plan if x[1]!=protected]\n", "    plan=[x for x in plan if x[1]!=protected] if _SADV_PROTECT else plan\n", 2)
crep("_S809_LOOK=3\n", "_S809_LOOK=3\n_S809_MINPX=50; _SADV_PROTECT=True   # 0927 h48: 卖单时机旋钮改成全局(默认 = 原版)\n", 1)
compile(ch, 'chassis', 'exec')
blob = base64.b64encode(zlib.compress(ch.encode('utf-8'), 9)).decode('ascii')
s = s[:m.start()] + "_V43_SRC = '" + blob + "'" + s[m.end():]
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("ALOOK = True; ALK_DEF = (4, 3); ALK_BIG = (48,47)", "ALOOK = True; ALK_DEF = (4, 3, 50, True); ALK_BIG = (48, 47, %d, %s)" % (minpx, prot))
rep("                        if _ALK['cur'] != _L and '_S738_LOOK' in _HY['ns']:\n"
    "                            _HY['ns']['_S738_LOOK'], _HY['ns']['_S809_LOOK'] = _L; _ALK['cur'] = _L; _ALK['log'].append((step, _L))\n",
    "                        if _ALK['cur'] != _L and '_S738_LOOK' in _HY['ns']:\n"
    "                            _HY['ns']['_S738_LOOK'], _HY['ns']['_S809_LOOK'], _HY['ns']['_S809_MINPX'], _HY['ns']['_SADV_PROTECT'] = _L; _ALK['cur'] = _L; _ALK['log'].append((step, _L))\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| BIG = 48/47, 门槛', minpx, '保护', prot)
