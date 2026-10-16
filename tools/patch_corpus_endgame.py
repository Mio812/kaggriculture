# -*- coding: utf-8 -*-
# 0926 细节缺陷: 语料续带(路线 id ≥ 10000)在 END_STEP(648 = d27)被路由强制切到 route 2 收官, 但再选打分时 rollout 用的是续带自己的收官
#   (_j1_full_route: rid ≥ 13 返回整带)⇒ 评估与执行不一致;NOSWITCH 白名单只含路由表里的整局录带(≥20), 0917 起加入的语料续带没同步。
#   修法: 语料续带不切 route 2(与 rollout 评估一致, 用续带自己的收官)。用法: python tools/patch_corpus_endgame.py <in.py> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
a = "if step >= END_STEP and not _state.get('tom') and rid not in NOSWITCH: vid = 2"
b = "if step >= END_STEP and not _state.get('tom') and rid not in NOSWITCH and rid < 10000: vid = 2"
n = s.count(a); assert n == 1, ('匹配数', n)
s = s.replace(a, b)
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
