# -*- coding: utf-8 -*-
# 0914 卫星块「借地」模式(VT7_SAT_MODE=takeover):不买 SE 象限, 在已有象限里挑 10 块当时空着(或长草)的格子种番茄;
#   路线自己的单位会照它的麦脚本浇水/收割这些格(PLANT WHEAT 落在占用格上失败且不耗种子), 我方两人只管种/浇/施肥/收/回仓。
#   成本降 $4000(地)⇒ 需求门槛更低;投影里地价按 0, 另加借地机会成本 SAT_TAKEOVER_COST(默认 2000 = 少收的麦)。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
old = "SAT_FORCE = os.environ.get('VT7_SAT_FORCE', '')                   # 校准用:\"STRAWBERRY@14\" 强制承诺\n"
new = old + "SAT_MODE = os.environ.get('VT7_SAT_MODE', 'land')                  # land = 买 SE 象限两行;takeover = 借已有象限的空格(0914)\nSAT_TAKEOVER_COST = float(os.environ.get('VT7_SAT_TAKEOVER_COST', '2000'))\n"
assert old in s; s = s.replace(old, new)
# 投影:takeover 模式地价 0 + 机会成本
old = "    land = 0 if 'SE' in (farm.get('unlocked_quadrants') or []) else 4000\n"
new = "    land = (SAT_TAKEOVER_COST if SAT_MODE == 'takeover' else (0 if 'SE' in (farm.get('unlocked_quadrants') or []) else 4000))\n"
assert old in s; s = s.replace(old, new)
# 承诺时选格:takeover ⇒ 已有象限里离仓最近的 10 个空/草格
old = ("            st['sat'] = {'crop': crop, 'start': day, 'days': days, 'nseed': nseed, 'idx': None, 'day': -1, 'net': net,\n"
       "                         'units': [{'row': TB_ROWS[0], 'ti': 0, 'picked': False}, {'row': TB_ROWS[1], 'ti': 0, 'picked': False}]}\n")
new = ("            rows = (list(TB_ROWS[0]), list(TB_ROWS[1]))\n"
       "            if SAT_MODE == 'takeover':\n"
       "                tiles = farm.get('tiles') or []; cand = []\n"
       "                for y in range(len(tiles)):\n"
       "                    for x in range(len(tiles[y])):\n"
       "                        t = tiles[y][x]\n"
       "                        if x in (4, 5) and y in (4, 5): continue\n"
       "                        if t is None or (isinstance(t, dict) and t.get('kind') in ('EMPTY', 'WEED')):\n"
       "                            cand.append((abs(x - 4) + abs(y - 4), x, y))\n"
       "                cand.sort()\n"
       "                pick = [(x, y) for _, x, y in cand[:10]]\n"
       "                if len(pick) < 6: pick = None\n"
       "                if pick:\n"
       "                    pick.sort(key=lambda q: (q[1], q[0]))\n"
       "                    rows = (pick[:len(pick) // 2], pick[len(pick) // 2:])\n"
       "            if SAT_MODE == 'takeover' and (not rows[0] or not rows[1]):\n"
       "                st['sat'] = False\n"
       "            else:\n"
       "                st['sat'] = {'crop': crop, 'start': day, 'days': days, 'nseed': nseed, 'idx': None, 'day': -1, 'net': net, 'mode': SAT_MODE,\n"
       "                             'units': [{'row': rows[0], 'ti': 0, 'picked': False}, {'row': rows[1], 'ti': 0, 'picked': False}]}\n")
assert old in s; s = s.replace(old, new)
# 控制器:行长度可变(不再固定 5);采购:takeover 不买地
old = "    while ti_state['ti'] < 5:\n        tx, ty = row[ti_state['ti']]\n        if pos[0] != tx: return ['EAST' if pos[0] < tx else 'WEST']\n        if pos[1] != ty: return ['SOUTH' if pos[1] < ty else 'NORTH']\n        t = tiles[ty][tx]; tile = t if isinstance(t, dict) else {'kind': ('EMPTY' if t is None else str(t))}\n        is_plant = tile.get('kind') == 'PLANT' and tile.get('crop') == crop\n"
new = "    while ti_state['ti'] < len(row):\n        tx, ty = row[ti_state['ti']]\n        if pos[0] != tx: return ['EAST' if pos[0] < tx else 'WEST']\n        if pos[1] != ty: return ['SOUTH' if pos[1] < ty else 'NORTH']\n        t = tiles[ty][tx]; tile = t if isinstance(t, dict) else {'kind': ('EMPTY' if t is None else str(t))}\n        is_plant = tile.get('kind') == 'PLANT' and tile.get('crop') == crop\n"
assert old in s; s = s.replace(old, new)
old = "        if day == sat['start']:\n            pre = ([['BUY_LAND']] if 'SE' not in (farm.get('unlocked_quadrants') or []) else []) + [['BUY_SEED', crop, sat['nseed']]] + pre\n"
new = "        if day == sat['start']:\n            pre = ([['BUY_LAND']] if (sat.get('mode', 'land') == 'land' and 'SE' not in (farm.get('unlocked_quadrants') or [])) else []) + [['BUY_SEED', crop, sat['nseed']]] + pre\n"
assert old in s; s = s.replace(old, new)
# 回仓:借地模式两人也回 (5,5) 附近仓核心格(任一)—— 控制器已用 (5,5);保持
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('takeover mode added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"SAT_ROUTE_SELLS = os.environ.get('VT7_SAT_ROUTE_SELLS'\"):\n"
new3 = ("    elif ln.startswith(\"SAT_MODE = os.environ.get('VT7_SAT_MODE'\"):\n        out.append('SAT_MODE = %r' % flags.get('SAT_MODE', 'land'))\n"
        "    elif ln.startswith(\"SAT_TAKEOVER_COST = float(os.environ.get('VT7_SAT_TAKEOVER_COST'\"):\n        out.append('SAT_TAKEOVER_COST = %.1f' % float(flags.get('SAT_TAKEOVER_COST', '2000')))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: SAT_MODE')
