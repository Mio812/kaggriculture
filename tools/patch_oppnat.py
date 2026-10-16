# -*- coding: utf-8 -*-
# 0926 对手计划意图(USER「只从数据上学习, 意图没学习到」): 同底盘镜像局(144 步逐格相同且钱差 0 = tetsutani/guru 类确定性程序)里,
#   再选 rollout 的对手模型从「我方表路线 ×J1_K」(统计)改成「对手原生路由按前两店算出的路线」(对手自己的计划), 648 起拼 2 号(与原生一致)。
#   其余局不变。用法: python tools/patch_oppnat.py <in.py(h28 起)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0\n",
    "            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0; _state['self_mirror'] = bool(nd == 0 and abs(lead) < 0.5)\n")
rep("    models = [enc(i) for i in seen[:J1_K]]\n    if OPPID:\n",
    "    models = [enc(i) for i in seen[:J1_K]]\n"
    "    if HYBRID and _state.get('self_mirror'):                             # 0926: 同底盘镜像局 ⇒ 对手模型 = 它的原生路线(意图), 不用表路线统计\n"
    "        try:\n"
    "            _ns = _HY['ns']; _s2 = tuple(shops[:2]); _un = _s2.count('YARN_STORE') <= 0\n"
    "            _v = _ns['_R108_SHOP_ROUTES'].get(_s2, 100) if _un else _ns['_R110_OLD_SHOPS'].get(_s2, 0)\n"
    "            if '_V92_TABLE' in _ns: _v = _ns['_V92_TABLE'].get(_s2, _v)\n"
    "            _oid = _v if _v < 13 else int((_R.get('v43_idmap') or {}).get(str(_v), -1))\n"
    "            if _oid in ROUTES:\n"
    "                _nk = ('nat', _oid)\n"
    "                if _nk not in cand: cand[_nk] = m.encode_tape(list(ROUTES[_oid][:END_STEP]) + list(ROUTES[END_ROUTE][END_STEP:]), 719, c)\n"
    "                models = [cand[_nk]]; _J1.setdefault('oppnat', []).append({'step': step, 'oid': _oid})\n"
    "        except Exception: pass\n"
    "    if OPPID:\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
