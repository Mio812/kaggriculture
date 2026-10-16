# -*- coding: utf-8 -*-
# 0927 h47b = h47 + 主影子失效时记下钱差符号:只有「对手比 Step1009 预测更有钱」(= 卖得更早, 前瞻改版的特征)才切大前瞻。
#   诊断:V2/V4/V5/L4847 改版在第 337-355 步失效时 模拟 − 实际 = −$114 ~ −$233(对手更有钱);ars 有 23% 局主影子一直吻合到 292-443 步,
#   失效时 +$232(对手更穷)⇒ 若第二影子没跟上某个 ars 变体, h47 会在这些局误切大前瞻;h47b 在影子失效后回到底盘原值。
#   非 money 原因的失效(pos / time …)保持 h47 行为。用法: python tools/patch_alook_dm.py <in.py(h47)> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("        if abs(L.money(op) - float(fr.get('money', 0) or 0)) > SH_TOL: _sh_off(step, 'money'); return None\n",
    "        _dm0 = L.money(op) - float(fr.get('money', 0) or 0)\n"
    "        if abs(_dm0) > SH_TOL: _SH['off_dm'] = _dm0; _sh_off(step, 'money'); return None   # 0927 h47b: 记下失效时钱差符号\n")
rep("and not _SH2.get('on') and (_SH.get('on') or (_SH.get('off_at') or (0,))[0] > 152):\n",
    "and not _SH2.get('on') and (_SH.get('on') or ((_SH.get('off_at') or (0,))[0] > 152 and _SH.get('off_dm', -1.0) < 0)):\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
