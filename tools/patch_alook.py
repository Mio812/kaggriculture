# -*- coding: utf-8 -*-
# 0927 h47 = h44 + 自适应提前卖前瞻(按对手意图切档, 不是固定参数):
#   扫描事实:镜像局「谁先卖谁赢」—— 我方前瞻 L > 对手大胜、相等大量平局、小于则输;但固定大 L(48/47)对非 Step1009 的镜像对手
#   (ars / guru v4 / 旧 tetsutani / V57)各 −3 局/32(集中抛售压价)⇒ 大 L 只该用在 Step1009 家族身上。
#   规则(每步 ≥144, 且 d6 逐格镜像且钱差 0 并已上锁, 且第二影子 ars 不在线):
#     主影子(Step1009 原版)逐步吻合到第 152 步之后(或仍在线)⇒ 对手 = Step1009 家族(原版或 152 步后才分叉的私有改版)⇒ ALK_BIG
#     (诊断 0927:主影子对 ars / guru v4 / V57 都在第 152 步 +$377 失效、对旧 tetsutani 第 92 步失效;对裸 Step1009 逐步钱差恒为 0;
#      对 V4(8/7)第一次差异在第 353 步 ⇒ 152 步签名把 Step1009 家族和老底盘分开)
#     其余 ⇒ 底盘原值 ALK_DEF(对老底盘镜像不付集中抛售的代价)
#   用法: python tools/patch_alook.py <in.py(h44)> <out.py> [BIG=48,47]
import sys, io
src, dst = sys.argv[1], sys.argv[2]
big = sys.argv[3] if len(sys.argv) > 3 else '48,47'
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n",
    "SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n"
    "ALOOK = True; ALK_DEF = (4, 3); ALK_BIG = (%s)          # 0927 h47: 自适应提前卖前瞻(_S738_LOOK, _S809_LOOK)\n"
    "_ALK = {'cur': None, 'log': []}\n" % big)
rep("                _ha = _HY['agent'](obs, config)\n",
    "                if ALOOK:                                                   # 0927 h47: 按对手意图切提前卖前瞻档\n"
    "                    try:\n"
    "                        if step == 0: _ALK['cur'] = None; _ALK['log'] = []\n"
    "                        _L = ALK_DEF\n"
    "                        if step >= 144 and _state.get('mlock') and _state.get('self_mirror') and not _SH2.get('on') and (_SH.get('on') or (_SH.get('off_at') or (0,))[0] > 152):\n"
    "                            _L = ALK_BIG                                    # Step1009 家族(过了 152 步签名)⇒ 抢先卖\n"
    "                        if _ALK['cur'] != _L and '_S738_LOOK' in _HY['ns']:\n"
    "                            _HY['ns']['_S738_LOOK'], _HY['ns']['_S809_LOOK'] = _L; _ALK['cur'] = _L; _ALK['log'].append((step, _L))\n"
    "                    except Exception: pass\n"
    "                _ha = _HY['agent'](obs, config)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| BIG', big)
