# -*- coding: utf-8 -*-
# 0927 换底座(USER「更换更强的底座吧」):把包内嵌底盘 _V43_SRC 换成新底盘源码(影子副本同源随之更新), 并给我方手写的原生对手模型
#   (oppnat 再选对手模型 / front_run 对手计划)补上新底盘路由的「毛线店 × 对手第 2 步签名 → 路线」规则(_V93_ROUTE_BY_RIVAL);
#   对手的「对手签名」= 我方第 2 步观测里的 (我方钱, 市场小麦库存)(与底盘 _router 在 step==2 的算法相同)。
#   用法: python tools/patch_chassis_swap.py <in.py(h39 系)> <out.py> <新底盘 main.py>
import sys, io, re, zlib, base64
src, dst, chs = sys.argv[1], sys.argv[2], sys.argv[3]
s = io.open(src, encoding='utf-8').read(); new = io.open(chs, encoding='utf-8').read()
compile(new, 'chassis', 'exec')
blob = base64.b64encode(zlib.compress(new.encode('utf-8'), 9)).decode('ascii')
m = re.search(r"^_V43_SRC = '[^']*'", s, re.M); assert m, 'no _V43_SRC'
s = s[:m.start()] + "_V43_SRC = '" + blob + "'" + s[m.end():]
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("            if '_V92_TABLE' in ns: vid = ns['_V92_TABLE'].get(shops, vid)       # 0926: 与底盘原生路由一致(毛线店对 → 9 号路线)\n",
    "            if '_V92_TABLE' in ns: vid = ns['_V92_TABLE'].get(shops, vid)       # 0926: 与底盘原生路由一致(毛线店对 → 9 号路线)\n"
    "            if 'YARN_STORE' in shops and _state.get('rkey_opp') in (ns.get('_V93_ROUTE_BY_RIVAL') or {}): vid = ns['_V93_ROUTE_BY_RIVAL'][_state['rkey_opp']]   # 0927 Step1009 路由\n")
rep("            if '_V92_TABLE' in _ns: _v = _ns['_V92_TABLE'].get(_s2, _v)\n",
    "            if '_V92_TABLE' in _ns: _v = _ns['_V92_TABLE'].get(_s2, _v)\n"
    "            if 'YARN_STORE' in _s2 and _state.get('rkey_opp') in (_ns.get('_V93_ROUTE_BY_RIVAL') or {}): _v = _ns['_V93_ROUTE_BY_RIVAL'][_state['rkey_opp']]   # 0927 Step1009 路由\n")
rep("    if step == 0:\n        _state.clear(); _state['route'] = 0\n",
    "    if step == 0:\n        _state.clear(); _state['route'] = 0\n"
    "    if step == 2:                                                          # 0927: 对手(同底盘)路由用的「对手签名」= 我方第 2 步 (钱, 市场小麦库存)\n"
    "        try: _state['rkey_opp'] = (round(float(obs['farms'][int(obs.get('player', 0))]['money']), 3), int(obs['market']['inventory']['WHEAT']))\n"
    "        except Exception: _state['rkey_opp'] = None\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| 新底盘源码', len(new), 'B → blob', len(blob), 'B')
