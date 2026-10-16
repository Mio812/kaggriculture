# -*- coding: utf-8 -*-
# 0927 h49 = h48b + 第 0 天现金底线:队 16688159 的开局在第 0-4 步抢着倒卖小麦 / 肥料, 让 Step1009 开局第 3 步的小麦往返亏 $13,
#   第 0 天末现金 $12 → $0 ⇒ 第 24 步 3 个雇工单全失败 ⇒ 第 1 天没人照顾牛 ⇒ 第 48 步 2 牛出逃 ⇒ 仿制对手 32/32 全负(均 −$34.5k)。
#   修法(疑难杂症教义「次日雇佣金必须圈存」):第 12-23 步买种子不让现金跌破 CASH_RESERVE($5, 够第 24 步 3 个雇工 $4);
#   正常局第 0 天末恒为 $12(64/64 局), 规则不触发, 与 Step1009 克隆的镜像关系不变。用法: python tools/patch_cashguard.py <in.py> <out.py>
import sys, io
src, dst = sys.argv[1], sys.argv[2]
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n",
    "SHADOW = True; SH_TOL = 15.0; SH_MIN_OVER = 14.0\n"
    "CASHGUARD = True; CASH_RESERVE = 5.0                                   # 0927 h49: 第 0 天现金底线\n"
    "def _cash_guard(obs, act):\n"
    "    me = int(obs.get('player', 0)); money = float(obs['farms'][me]['money'])\n"
    "    mk = [list(o) for o in (act.get('market') or [])]\n"
    "    if any(o and o[0] == 'SELL' for o in mk): return act\n"
    "    sp = (_HY.get('ns') or {}).get('SEED_PRICE') or {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}\n"
    "    px = (obs.get('market') or {}).get('prices') or {}\n"
    "    def cost(o):\n"
    "        if not o or len(o) < 3: return 0.0\n"
    "        if o[0] == 'BUY_SEED': return float(sp.get(o[1], 0)) * max(0, int(o[2]))\n"
    "        if o[0] == 'BUY_PRODUCT': return float(px.get(o[1], 0)) * max(0, int(o[2]))\n"
    "        return 0.0\n"
    "    total = sum(cost(o) for o in mk)\n"
    "    if money - total >= CASH_RESERVE: return act\n"
    "    changed = False\n"
    "    for o in reversed(mk):\n"
    "        if o and o[0] == 'BUY_SEED' and len(o) >= 3:\n"
    "            unit = float(sp.get(o[1], 0))\n"
    "            while int(o[2]) > 0 and money - total < CASH_RESERVE:\n"
    "                o[2] = int(o[2]) - 1; total -= unit; changed = True\n"
    "        if money - total >= CASH_RESERVE: break\n"
    "    if not changed: return act\n"
    "    _state['cash_guard'] = _state.get('cash_guard', 0) + 1\n"
    "    return dict(act, market=[o for o in mk if not (o and o[0] == 'BUY_SEED' and len(o) >= 3 and int(o[2]) <= 0)])\n")
rep("                _ha = _HY['agent'](obs, config)\n",
    "                _ha = _HY['agent'](obs, config)\n"
    "                if CASHGUARD and 12 <= step <= 23:                          # 0927 h49: 第 0 天买种子不让现金跌破底线(保第 24 步雇工)\n"
    "                    try: _ha = _cash_guard(obs, _ha)\n"
    "                    except Exception: pass\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst)
