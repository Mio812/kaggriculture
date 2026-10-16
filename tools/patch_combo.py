# -*- coding: utf-8 -*-
# 0926 组合包: 在 h28 上按开关叠加 意图层三件(各自单测见 gate_h35/h36/h37b):
#   oppnat  = 同底盘镜像局再选的对手模型 = 对手原生路线(tools/patch_oppnat.py);若开了影子且影子已关(对手偏离原生), 不再用原生模型
#   shadow  = 对手影子副本 → CXD(tools/patch_shadow.py)
#   tielock = 完全镜像局也上锁(MLOCK_LEAD −0.5), 影子一关即在下一个再选步解锁(tools/patch_tielock.py 的逻辑)
#   用法: python tools/patch_combo.py <h28.py> <out.py> oppnat,shadow[,tielock]
import sys, io, subprocess, os, tempfile
src, dst, flags = sys.argv[1], sys.argv[2], set(sys.argv[3].split(','))
HERE = os.path.dirname(os.path.abspath(__file__))
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
if 'shadow' in flags:                                                   # 影子块整段来自 patch_shadow.py(先落地到临时文件再读回)
    tmp_in = tempfile.mktemp(suffix='.py'); tmp_out = tempfile.mktemp(suffix='.py')
    io.open(tmp_in, 'w', encoding='utf-8', newline='\n').write(s)
    subprocess.check_call([sys.executable, os.path.join(HERE, 'patch_shadow.py'), tmp_in, tmp_out])
    s = io.open(tmp_out, encoding='utf-8').read(); os.remove(tmp_in); os.remove(tmp_out)
line = "            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0\n"
extra = "; _state['self_mirror'] = bool(nd == 0 and abs(lead) < 0.5); _state['mlock_tie'] = bool(nd == 0 and abs(lead) < 0.5)\n"
rep(line, line[:-1] + extra)
if 'oppnat' in flags:
    guard = "_state.get('self_mirror') and (not SHADOW or _SH.get('on'))" if 'shadow' in flags else "_state.get('self_mirror')"
    rep("    models = [enc(i) for i in seen[:J1_K]]\n    if OPPID:\n",
        "    models = [enc(i) for i in seen[:J1_K]]\n"
        "    if HYBRID and " + guard + ":                  # 0926: 同底盘镜像局 ⇒ 对手模型 = 它的原生路线(意图)\n"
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
if 'tielock' in flags:
    assert 'shadow' in flags, 'tielock 需要 shadow'
    rep("MLOCK = True; MLOCK_LEAD = 1.0;", "MLOCK = True; MLOCK_LEAD = -0.5;")
    rep("        if _state.get('mlock') and step in MLOCK_CHECKS:\n",
        "        if _state.get('mlock') and _state.get('mlock_tie') and step in J1C_STEPS[1:] and not _SH.get('on'):   # 0926: 影子已关 ⇒ 平局锁解除\n"
        "            nr = _mlock_native_route(obs)\n"
        "            if nr is not None:\n"
        "                _state['mlock'] = False; _state['route'] = nr\n"
        "                _J1.setdefault('mlock', []).append({'step': step, 'act': 'unlock-shadow', 'native': nr, 'sh_off': _SH.get('off_at')})\n"
        "                return False\n"
        "        if _state.get('mlock') and step in MLOCK_CHECKS:\n")
if 'shpriv' in flags:                                                   # 再选 rollout 初始状态: 对手私有 = 影子追踪值(原: 拿我方私有冒充)
    assert 'shadow' in flags, 'shpriv 需要 shadow'
    a = "    S_est = m.encode_state(obs, my, c, obs.get('private'))\n"
    i0, i1 = s.index('def _j1c_repick('), s.index('def _j1_engine(')
    k = s.index(a, i0); assert k < i1
    s = s[:k] + "    S_est = m.encode_state(obs, my, c, _SH['priv'] if (SHADOW and _SH.get('on') and _SH.get('priv')) else obs.get('private'))   # 0926: 对手私有 = 影子追踪值\n" + s[k + len(a):]
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', sorted(flags), src, '->', dst)
