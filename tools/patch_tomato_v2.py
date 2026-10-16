# -*- coding: utf-8 -*-
# 0928 h51t2 = h50 + 收官番茄块 v2(多年生番茄日程;v1 用瓜的一次性日程只收 6-9 个、反亏 ~7k)。
#   引擎规则(ENGINE_RULES §4/§5):番茄 {seed 50, first_yield 8, interval 1, max_yield 4, 持续};种植日算未浇(当天必浇);隔天不浇即死;
#   第 d 夜结算 since = d+1 − 种植日 − 8 ≥ 0 ⇒ 产 +1, 当天浇过且在施肥期 +2;yield 封顶 4, 收获后植株保留。
#   种植日 P=18 ⇒ 第 25/26/27/28 夜各结算一次;日程:18 种 + 浇 · 20/22/24 浇 · 25 浇 + 施肥(覆盖 25-27) · 26/27 收 + 浇 · 28 收 + 浇 + 施肥 · 29 收。
#   肥料:第 25 / 28 天开工前仓里肥 < 格数 ⇒ 当步买够;工人先 PICKUP 肥再去地里。开关:到第 18 天已开的店里 披萨 + 农贸 ≥ SE_MIN_PF;底盘自己之后要买地 ⇒ 不做。
#   用法: python tools/patch_tomato_v2.py <in.py(h50)> <out.py> [MIN_PF=3]
import sys, io
src, dst = sys.argv[1], sys.argv[2]
minpf = int(sys.argv[3]) if len(sys.argv) > 3 else 3
s = io.open(src, encoding='utf-8').read()
def rep(a, b, n=1):
    global s
    c = s.count(a); assert c == n, ('匹配数', c, a[:90]); s = s.replace(a, b)
rep("SEBLOCK = False\nSE_DAY = 12; SE_CROP = 'MELON'; SE_TILES = 15\n",
    "SEBLOCK = True; SE_MIN_PF = %d                                          # 0928 h51t2: 收官番茄块 v2(多年生日程)\nSE_DAY = 18; SE_CROP = 'TOMATO'; SE_TILES = 10\n" % minpf)
rep("            if day != SE_DAY or hour > 6: return A\n",
    "            if day != SE_DAY or hour > 6: return A\n"
    "            _shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])\n"
    "            if sum(1 for _x in _shops if _x in ('PIZZA_SHOP', 'FARMERS_MARKET')) < SE_MIN_PF: S['phase'] = 'done'; return A   # 0928: 番茄需求不足不做\n"
    "            if tape and any(o and o[0] == 'BUY_LAND' for a in tape[day * 24:] for o in (a.get('market') or [])): S['phase'] = 'done'; return A   # 0928: 底盘自己要买地 ⇒ 不抢\n")
# 1) 日程:番茄走多年生分支
rep('''    seed, fy, my, cap = _SE_CROP_P[SE_CROP]
    if day == S['plant_day']: return 'plant', 3, list(S['tiles'])
''', '''    seed, fy, my, cap = _SE_CROP_P[SE_CROP]
    if day == S['plant_day']: return 'plant', 3, list(S['tiles'])
    if SE_CROP == 'TOMATO':                                                # 0928 h51t2: 多年生番茄日程(种植日 P;P+7..P+10 四次结算)
        a = day - S['plant_day']; T = list(S['tiles'])
        if a in (2, 4, 6): return 'water', 2, T
        if a == 7: return 'wf', 3, T
        if a in (8, 9): return 'hw', 3, T
        if a == 10: return 'hwf', 3, T
        if a == 11: return 'h', 2, T
        return None, 0, []
''')
# 2) 结束判定:番茄到 P+11 才结束
rep("        if task is None and day > S['plant_day'] + my: S['phase'] = 'done'\n",
    "        if task is None and day > S['plant_day'] + (11 if SE_CROP == 'TOMATO' else my): S['phase'] = 'done'\n")
# 3) 施肥日开工前补肥料(仓里肥 < 格数 ⇒ 当步买齐)
rep("        if task and S['hired_day'] != day and hour <= 8 and not later_native_hire and len(farm.get('hands') or []) + parent_hires == expected:\n",
    "        if task in ('wf', 'hwf') and hour <= 2 and S.get('fert_bought') != day:\n"
    "            _need = len(S['tiles'])                                        # 0928 v3: 买足(底盘也在用 / 卖仓里的肥)\n"
    "            if _need > 0 and len(market) < 10: market.append(['BUY_PRODUCT', 'FERTILIZER', _need]); S['fert_bought'] = day; S['log'].append((step, 'fert', _need))\n"
    "        if task and S['hired_day'] != day and hour <= 8 and not later_native_hire and (SE_CROP == 'TOMATO' or len(farm.get('hands') or []) + parent_hires == expected):   # 0928 v3\n")
# 4) 单位动作:番茄新任务
rep("                if task in ('harvest1', 'harvest2') and carry >= 12:                # 背包够多先回仓(仓快满则原地等卖单腾位)\n",
    "                if SE_CROP == 'TOMATO' and task in ('wf', 'hw', 'hwf', 'h'):        # 0928 h51t2: 番茄 收 / 浇 / 施肥\n"
    "                    fert_carry = int(inv.get('FERTILIZER', 0) or 0); need_f = task in ('wf', 'hwf')\n"
    "                    mylist = assign[i]\n"
    "                    todo_f = [t for t in mylist if isinstance(tiles[t[1]][t[0]], dict) and tiles[t[1]][t[0]].get('crop') == SE_CROP and int(tiles[t[1]][t[0]].get('fertilized_until_day', -1) or -1) < day]\n"
    "                    _sf = int(((priv.get('shed') or {}).get('FERTILIZER', 0)) or 0)\n"
    "                    if need_f and todo_f and fert_carry < len(todo_f) and carry == 0 and _sf > 0:   # 0928 v3: 仓里有肥才回去取(防来回走)\n"
    "                        w = _se_walk(pos, home)\n"
    "                        if w: hands[i] = w; continue\n"
    "                        hands[i] = ['PICKUP', 'FERTILIZER', min(_sf, len(todo_f) - fert_carry)]; continue\n"
    "                    for t in mylist:\n"
    "                        x, y = t; tile = tiles[y][x]\n"
    "                        if not (isinstance(tile, dict) and tile.get('crop') == SE_CROP): continue\n"
    "                        if task in ('hw', 'hwf', 'h') and int(tile.get('yield_units', 0) or 0) > 0:\n"
    "                            w = _se_walk(pos, t); cmd = w if w else ['HARVEST']; break\n"
    "                        if task != 'h' and not tile.get('watered_today'):\n"
    "                            w = _se_walk(pos, t); cmd = w if w else ['WATER']; break\n"
    "                        if need_f and fert_carry > 0 and int(tile.get('fertilized_until_day', -1) or -1) < day:\n"
    "                            w = _se_walk(pos, t); cmd = w if w else ['FERTILIZE']; break\n"
    "                    if cmd is None and carry:\n"
    "                        w = _se_walk(pos, home); cmd = w if w else ['DROP']\n"
    "                    hands[i] = cmd or ['PASS']; continue\n"
    "                if task in ('harvest1', 'harvest2') and carry >= 12:                # 背包够多先回仓(仓快满则原地等卖单腾位)\n")
io.open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('patched', src, '->', dst, '| MIN_PF', minpf)
