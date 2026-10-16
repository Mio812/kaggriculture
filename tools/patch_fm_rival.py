# -*- coding: utf-8 -*-
# 0927 h41b:新底盘(Step1009)在 CXD 之后还有多层卖单重排, 它们调 _v44y_factor_margin(orders, ...) 时把「我方自己的单子」当对手模型,
#   会冲掉影子信息。修法:在我方底盘命名空间里包装 _v44y_factor_margin —— 影子在线且本步有预测时, 对手模型统一换成影子预测的对手真实市场单。
#   (影子自己那份底盘命名空间不动。)用法: python tools/patch_fm_rival.py <in.py(h41 系)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("        if HY_OPEN_UNITS >= 0 and '_OPEN_UNITS' in ns: ns['_OPEN_UNITS'] = HY_OPEN_UNITS",
    "        if SHADOW and callable(ns.get('_v44y_factor_margin')):            # 0927 h41b: 各层卖单重排的对手模型 = 影子预测(在线时)\n"
    "            _fm0 = ns['_v44y_factor_margin']\n"
    "            def _fm_rival(rival, inv0, stock, params, *a, **k):\n"
    "                _p = _SH.get('pred_mk')\n"
    "                return _fm0(_p if _p else rival, inv0, stock, params, *a, **k)\n"
    "            ns['_v44y_factor_margin'] = _fm_rival; _HY['fm_patched'] = True\n"
    "        if HY_OPEN_UNITS >= 0 and '_OPEN_UNITS' in ns: ns['_OPEN_UNITS'] = HY_OPEN_UNITS")
rep("                            _nsx['_CXD_MODELS'][:] = [_mk] if _mk else []\n",
    "                            _nsx['_CXD_MODELS'][:] = [_mk] if _mk else []\n"
    "                            _SH['pred_mk'] = _mk if _mk else None\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
