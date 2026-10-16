# -*- coding: utf-8 -*-
# 0926 同底盘镜像(144 步逐格相同且钱差 0)时跳过 144 步再选 —— 不换语料续带, 走我方 d6 人群胜率表为这组店选的路线(_state['route'] = TABLE 选择),
#   216 步起照常再选。动机(knife_selfm_h26 解剖): 镜像局里换语料带后计划与裸底盘几乎相同(买畜/种植逐项相同), 胜负差在执行细节(负局少喂 5.5 / 少照料 2.4 / 多浇 17);
#   表路线是底盘原生家族路线(执行与反应层配套), 又与对手的原生选择不同(打破镜像)。
#   用法: python tools/patch_sm144.py <in.py> <out.py>(作用于含新版镜像锁 _mlock_gate 的包)
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
a = ("            if mir and lead >= MLOCK_LEAD: _state['mlock'] = True; _state['mlock_prov'] = True\n"
     "            return bool(_state.get('mlock'))\n")
b = ("            if mir and lead >= MLOCK_LEAD: _state['mlock'] = True; _state['mlock_prov'] = True\n"
     "            if mir and abs(lead) < 0.5: _J1.setdefault('mlock', []).append({'step': step, 'act': 'sm144_skip'}); return True   # 0926: 同底盘镜像 ⇒ 144 步不再选(走表路线)\n"
     "            return bool(_state.get('mlock'))\n")
n = s.count(a)
assert n == 1, ('匹配数', n)
s = s.replace(a, b)
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
