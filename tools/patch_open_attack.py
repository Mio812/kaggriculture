# -*- coding: utf-8 -*-
# 0927 冲刺 h50 = h49 + 攻击型开局(自有模块 1):第 0-47 步(第 0-1 天)用队 16688159 的固定开局带(两局逐步相同;第 0-4 步抢倒小麦 / 肥料,
#   让 Step1009 开局的往返交易亏钱 ⇒ 对手第 0 天末现金 $0 ⇒ 第 24 步雇不起人 ⇒ 第 48 步 2 牛出逃;对旧 tetsutani 类不做往返的开局中性),
#   第 48 步起交回底盘;底盘每步照常调用以维持内部状态, 只在前 48 步用开局带覆盖输出(影子 commit 用覆盖后的动作)。
#   用法: python tools/patch_open_attack.py <in.py(h49)> <out.py> <开局带 json>
import sys, io, json
src, dst, tapef = sys.argv[1], sys.argv[2], sys.argv[3]
s = io.open(src, encoding='utf-8').read(); tape = json.load(open(tapef))
assert len(tape) == 48
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("CASHGUARD = True; CASH_RESERVE = 5.0                                   # 0927 h49: 第 0 天现金底线\n",
    "CASHGUARD = True; CASH_RESERVE = 5.0                                   # 0927 h49: 第 0 天现金底线\n"
    "OPEN_ATTACK = True; _OPEN_TAPE = json.loads(%r)          # 0927 h50: 攻击型开局带(第 0-47 步)\n" % json.dumps(tape))
rep("                if CASHGUARD and 12 <= step <= 23:                          # 0927 h49: 第 0 天买种子不让现金跌破底线(保第 24 步雇工)\n",
    "                if OPEN_ATTACK and step < len(_OPEN_TAPE) and _OPEN_TAPE[step] is not None:   # 0927 h50: 攻击型开局覆盖底盘输出\n"
    "                    _ha = json.loads(json.dumps(_OPEN_TAPE[step]))\n"
    "                if CASHGUARD and 12 <= step <= 23:                          # 0927 h49: 第 0 天买种子不让现金跌破底线(保第 24 步雇工)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| 开局带 48 步')
