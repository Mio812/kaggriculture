# -*- coding: utf-8 -*-
# 0925 按步再选预算 + 溢出池封顶(BUDGET_STEPS)补丁 —— 作用于 dev_vT7.py(env 旗标)或已打包文件(字面旗标)。
#   证据: 天梯日志 3/3 局 step144 = 8.03-8.04 s(J1C_BUDGET=8 顶满);Kaggle ≈ 本机空载 3× 慢 ⇒ 线上 144 步只评估 ~85 候选(本地闸门 213);
#         B3(预算 3 s ≈ 线上)对 B8 四池合并 z −2.34, p 0.020 ⇒ 线上 h20 被慢机器削弱。
#   规则: 预算 = BUDGET_STEPS.get(步, J1C_BUDGET), 再封顶到 remainingOverageTime − RESERVE − PER_STEP × (之后还剩的再选步数), 下限 0.5 s。
#         本地 kagsim 的 remainingOverageTime 恒为 60 ⇒ 本地封顶不触发(本地行为 = 按步预算)。
#   用法: python tools/patch_budget.py <in.py> <out.py> [literal "144:20,216:12,288:8,360:8"]
import sys, io
src, dst = sys.argv[1], sys.argv[2]; literal = len(sys.argv) > 3 and sys.argv[3] == 'literal'; steps = sys.argv[4] if len(sys.argv) > 4 else '144:20,216:12,288:8,360:8'
s = io.open(src, encoding='utf-8').read()
def rep(a, b, count=1):
    global s
    n = s.count(a); assert n == count, ('匹配数', n, a[:80]); s = s.replace(a, b)
if literal:
    import re
    m = re.search(r"^J1C_S = \d+; J1C_BUDGET = [\d.]+\n", s, re.M); assert m, 'J1C_BUDGET 字面行'
    line = m.group(0)
    d = {int(k): float(v) for k, v in (x.split(':') for x in steps.split(',') if x)}
    rep(line, line + "J1C_BUDGET_STEPS = %r; J1C_OVER_RESERVE = 6.0; J1C_OVER_PER_STEP = 4.0   # 0925 按步预算 + 溢出池封顶\n" % d)
else:
    a = "J1C_S = int(os.environ.get('VT7_J1C_S', '3')); J1C_BUDGET = float(os.environ.get('VT7_J1C_BUDGET', '0.75'))"
    i = s.index(a); j = s.index('\n', i) + 1
    s = s[:j] + ("J1C_BUDGET_STEPS = {int(k): float(v) for k, v in (x.split(':') for x in os.environ.get('VT7_J1C_BUDGET_STEPS', '').split(',') if x)}   # 0925: 按步预算(线上机器 ~3× 慢, 见 tools/patch_budget.py)\n"
                 "J1C_OVER_RESERVE = float(os.environ.get('VT7_J1C_OVER_RESERVE', '6')); J1C_OVER_PER_STEP = float(os.environ.get('VT7_J1C_OVER_PER_STEP', '4'))\n") + s[j:]
rep("def _j1c_repick(obs, step):\n",
    "def _j1c_budget(obs, step):\n"
    "    \"\"\"0925: 本步再选预算 = 按步预算(缺省 J1C_BUDGET), 封顶到 剩余溢出时间 − 保留 − 之后每个再选步的预留。\"\"\"\n"
    "    b = J1C_BUDGET_STEPS.get(int(step), J1C_BUDGET)\n"
    "    try:\n"
    "        rem = float(obs.get('remainingOverageTime', 60))\n"
    "        later = sum(1 for s_ in J1C_STEPS if s_ > step)\n"
    "        b = max(0.5, min(b, rem - J1C_OVER_RESERVE - J1C_OVER_PER_STEP * later))\n"
    "    except Exception:\n"
    "        pass\n"
    "    return b\n"
    "\n\n"
    "def _j1c_repick(obs, step):\n")
rep("    t0 = _t.time(); m, c = _j1_engine()\n    cur = _state['route']\n", "    t0 = _t.time(); m, c = _j1_engine(); _bud = _j1c_budget(obs, step)\n    cur = _state['route']\n")
rep("                    if _t.time() - t0 > J1C_BUDGET and scores: break\n", "                    if _t.time() - t0 > _bud and scores: break\n")
rep("        if _t.time() - t0 > J1C_BUDGET and bestv is not None: break\n", "        if _t.time() - t0 > _bud and bestv is not None: break\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, ('literal ' + steps) if literal else '(env)')
