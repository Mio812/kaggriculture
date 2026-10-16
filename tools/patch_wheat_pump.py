# -*- coding: utf-8 -*-
# 0928 h51w = h50 + 小麦往返(镜像局小技巧, 学自队 16839983 真局 114254446):第 WP_FROM 天起, 每 4 小时整点(h4/8/12/16/20)现金 ≥ WP_CASH 时
#   买 WP_Q 件小麦, 下一小时只卖出这批(不动饲料麦);每轮约 +$4(价格按存量取整跳动), 整局约 +$400 —— 镜像局常以几百块定胜负。
#   用法: python tools/patch_wheat_pump.py <in.py(h50)> <out.py> [Q=60] [FROM_DAY=10] [CASH=4000]
import sys, io
src, dst = sys.argv[1], sys.argv[2]
q = int(sys.argv[3]) if len(sys.argv) > 3 else 60; d0 = int(sys.argv[4]) if len(sys.argv) > 4 else 10; cash = float(sys.argv[5]) if len(sys.argv) > 5 else 4000.0
s = io.open(src, encoding='utf-8').read()
def rep(a, b):
    global s
    n = s.count(a); assert n == 1, ('匹配数', n, a[:90]); s = s.replace(a, b)
rep("CASHGUARD = True; CASH_RESERVE = 5.0                                   # 0927 h49: 第 0 天现金底线\n",
    "CASHGUARD = True; CASH_RESERVE = 5.0                                   # 0927 h49: 第 0 天现金底线\n"
    "WPUMP = True; WP_Q = %d; WP_FROM = %d; WP_CASH = %.1f; _WP = {'held': 0, 'n': 0, 'log': []}   # 0928 h51w: 小麦往返\n"
    "def _wheat_pump(obs, act, step):\n"
    "    if step == 0: _WP['held'] = 0; _WP['n'] = 0; _WP['log'] = []\n"
    "    d, h = step // 24, step %% 24\n"
    "    if d < WP_FROM or step >= 715: return act\n"
    "    mk = [list(o) for o in (act.get('market') or [])]\n"
    "    if _WP['held'] > 0:                                                     # 上一步买进的这批, 本步原样卖出\n"
    "        q = _WP['held']; _WP['held'] = 0\n"
    "        sh = int(((obs.get('private') or {}).get('shed') or {}).get('WHEAT', 0))\n"
    "        q = min(q, sh - _WP.get('base', sh))                             # 只卖本批实际买进的量(买单失败 / 被领走时不动饲料麦)\n"
    "        if q > 0 and len(mk) < 10: mk.insert(0, ['SELL', 'WHEAT', q]); _WP['n'] += 1   # 放最前:先回笼现金再给底盘买东西\n"
    "        return dict(act, market=mk)\n"
    "    if h %% 4 == 0 and h > 0 and h < 23 and len(mk) < 10:\n"
    "        me = int(obs.get('player', 0)); money = float(obs['farms'][me]['money'])\n"
    "        px = float(((obs.get('market') or {}).get('prices') or {}).get('WHEAT', 0) or 0)\n"
    "        spend = sum(1 for o in mk if o and o[0] in ('BUY_PRODUCT', 'BUY_SEED', 'BUY_ANIMAL', 'BUY_LAND', 'HIRE'))\n"
    "        shed = sum(int(v) for v in (((obs.get('private') or {}).get('shed') or {}).values()))\n"
    "        if money >= WP_CASH and px > 0 and spend == 0 and shed + WP_Q <= 95 and not any(o and o[0] == 'SELL' and o[1] == 'WHEAT' for o in mk):\n"
    "            mk.append(['BUY_PRODUCT', 'WHEAT', WP_Q]); _WP['held'] = WP_Q; _WP['log'].append(step)\n"
    "            _WP['base'] = int(((obs.get('private') or {}).get('shed') or {}).get('WHEAT', 0))\n"
    "            return dict(act, market=mk)\n"
    "    return act\n" % (q, d0, cash))
rep("                if CASHGUARD and 12 <= step <= 23:                          # 0927 h49: 第 0 天买种子不让现金跌破底线(保第 24 步雇工)\n",
    "                if WPUMP:                                                   # 0928 h51w: 小麦往返\n"
    "                    try: _ha = _wheat_pump(obs, _ha, step)\n"
    "                    except Exception: pass\n"
    "                if CASHGUARD and 12 <= step <= 23:                          # 0927 h49: 第 0 天买种子不让现金跌破底线(保第 24 步雇工)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| Q', q, 'FROM', d0, 'CASH', cash)
