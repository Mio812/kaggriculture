# -*- coding: utf-8 -*-
# 0926 h40 = h39 + 容错影子:
#   · 位置不符(对手换计划)⇒ 照旧永久关闭(下一个再选步解平局锁)。
#   · 只是卖单 / 钱不符 ⇒ 不关:用公开市场库存残差校正对手仓存(商店抽货确定;$1 卖出不加库存 = 饱和边缘不精确), 继续跟踪。
#   · 自评:最近 SH_WIN 步中「库存残差全 0 且钱在容差内」的比例 = acc;acc ≥ SH_ACC 才把影子预测交给 CXD, 否则 CXD 用默认假设;
#     平局锁解除条件 = 影子关闭 或 acc < SH_ACC(在再选步)。
#   用法: python tools/patch_tolerant.py <h39.py> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n",
    "SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\nSH_WIN = 48; SH_ACC = 0.9                                             # 0926 h40: 容错影子(自评窗口 / 准确率门槛)\n")
rep("        fr = obs['farms'][op]\n"
    "        if abs(L.money(op) - float(fr.get('money', 0) or 0)) > SH_TOL: _sh_off(step, 'money'); return None\n"
    "        FLEN, FBASE, MAXU = c['FLEN'], c['FBASE'], c['MAXU']; d = FBASE + op * FLEN; nu = int(S2[d + 3])\n"
    "        pos_sim = [[int(S2[d + 4 + u]), int(S2[d + 4 + MAXU + u])] for u in range(nu)]\n"
    "        pos_real = ([list(fr.get('farmer') or [4, 4])] + [list(h) for h in (fr.get('hands') or [])])[:MAXU]\n"
    "        if pos_sim != pos_real: _sh_off(step, 'pos'); return None\n"
    "        _SH['priv'] = _sh_decode(S2, op, m, c)\n",
    "        fr = obs['farms'][op]\n"
    "        FLEN, FBASE, MAXU = c['FLEN'], c['FBASE'], c['MAXU']; d = FBASE + op * FLEN; nu = int(S2[d + 3])\n"
    "        pos_sim = [[int(S2[d + 4 + u]), int(S2[d + 4 + MAXU + u])] for u in range(nu)]\n"
    "        pos_real = ([list(fr.get('farmer') or [4, 4])] + [list(h) for h in (fr.get('hands') or [])])[:MAXU]\n"
    "        if pos_sim != pos_real: _sh_off(step, 'pos'); return None\n"
    "        pv = _sh_decode(S2, op, m, c); inv = ((obs.get('market') or {}).get('inventory')) or {}; exact = abs(L.money(op) - float(fr.get('money', 0) or 0)) <= SH_TOL\n"
    "        for _i, _nm in enumerate(m.ITEM_NAMES[:9]):                       # 0926 h40: 库存残差 = 对手比预测多卖出的净件数 ⇒ 校正其仓存\n"
    "            _r = int(inv.get(_nm, 0) or 0) - int(S2[12 + _i])\n"
    "            if _r:\n"
    "                exact = False; _q = max(0, int(pv['shed'].get(_nm, 0)) - _r)\n"
    "                if _q: pv['shed'][_nm] = _q\n"
    "                else: pv['shed'].pop(_nm, None)\n"
    "        _hist = _SH.setdefault('hist', []); _hist.append(1 if exact else 0); del _hist[:-SH_WIN]\n"
    "        _SH['acc'] = sum(_hist) / float(len(_hist)); _SH['nmiss'] = _SH.get('nmiss', 0) + (0 if exact else 1)\n"
    "        _SH['priv'] = pv\n")
rep("                            _nsx['_CXD_MODELS'][:] = [_mk] if _mk else []\n",
    "                            _nsx['_CXD_MODELS'][:] = [_mk] if (_mk and _SH.get('acc', 1.0) >= SH_ACC) else []   # 0926 h40: 影子自评准确率不足 ⇒ 默认假设\n")
rep("        if _state.get('mlock') and _state.get('mlock_tie') and step in J1C_STEPS[1:] and not _SH.get('on'):",
    "        if _state.get('mlock') and _state.get('mlock_tie') and step in J1C_STEPS[1:] and (not _SH.get('on') or _SH.get('acc', 1.0) < SH_ACC):")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
