# -*- coding: utf-8 -*-
# 0926 h37b: 完全镜像局(d6 逐格相同且钱差 0)的「平局锁」只在影子副本确认对手仍是原生克隆时维持;影子一关(对手偏离原生计划 / 版本不同),
#   下一个再选步(216/288/360)解锁、当前路线设为底盘在跑的原生路线后照常再选(判断型对手不白送)。输入须为 h37(MLOCK_LEAD -0.5 + 影子)。
#   用法: python tools/patch_tielock.py <in.py> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0\n",
    "            _state['mlock_decided'] = True; nd, lead = _mlock_diff(obs); mir = nd == 0; _state['mlock_tie'] = bool(nd == 0 and abs(lead) < 0.5)\n")
rep("        if _state.get('mlock') and step in MLOCK_CHECKS:\n",
    "        if _state.get('mlock') and _state.get('mlock_tie') and step in J1C_STEPS[1:] and not _SH.get('on'):   # 0926 h37b: 影子已关 ⇒ 平局锁解除\n"
    "            nr = _mlock_native_route(obs)\n"
    "            if nr is not None:\n"
    "                _state['mlock'] = False; _state['route'] = nr\n"
    "                _J1.setdefault('mlock', []).append({'step': step, 'act': 'unlock-shadow', 'native': nr, 'sh_off': _SH.get('off_at')})\n"
    "                return False\n"
    "        if _state.get('mlock') and step in MLOCK_CHECKS:\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
