# -*- coding: utf-8 -*-
# 0926 细节缺陷: 底盘终局规划器(_shadow_terminal, 第 712 步起)只在「当前路线 == 2」时启动, 底盘 ~20 处前瞻层写死 routes[2 if t>=648 else route];
#   我方 NOSWITCH(语料续带 / 13-91 号路线 648 步后不切 2 号, vT7 自研身体时代的规则, 换 tetsutani 底盘时没改)
#   ⇒ 自镜像网格 924 前 32 局: 我方 711 步 32/32 在语料续带上, 规划器 32/32 拒绝;对手 29/32 接管、每局改 ~6 步。
#   修法(mode=a): 648 步起所有路线(番茄变体除外)切 2 号 = 与原生底盘一致;再选 rollout 同步拼 2 号收官(评估 = 执行)。
#   mode=b: 只在第 711 步切 2 号(保留续带自己的 648-710 收官, 只让终局规划器启动);rollout 不变。
#   用法: python tools/patch_route2_endgame.py <in.py> <out.py> [a|b]
import sys, io
src, dst = sys.argv[1], sys.argv[2]; mode = sys.argv[3] if len(sys.argv) > 3 else 'a'
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
if mode == 'a':
    rep("if step >= END_STEP and not _state.get('tom') and rid not in NOSWITCH: vid = 2",
        "if step >= END_STEP and not _state.get('tom'): vid = 2   # 0926: 所有路线 648 起切 2 号(底盘终局规划器 + 前瞻层都按 2 号)")
    rep("    if rid in NOSWITCH or rid >= 13: return T\n",
        "    if len(T) < END_STEP: return T                                    # 0926: 评估与执行一致, 一律拼 2 号收官\n")
elif mode == 'b':
    rep("if step >= END_STEP and not _state.get('tom') and rid not in NOSWITCH: vid = 2",
        "if (step >= END_STEP and not _state.get('tom') and rid not in NOSWITCH) or (step >= 711 and not _state.get('tom')): vid = 2   # 0926: 711 起切 2 号(终局规划器启动)")
else:
    raise SystemExit('mode 只能是 a / b')
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', mode, src, '->', dst)
