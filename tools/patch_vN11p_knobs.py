# 给 vN11p 补 SEARCH_SPACE.md 第五节的 22 个旋钮; 默认值 = 现行行为(改完必须做逐元等价核对)
import re, sys
p = '/home/mio/kaggriculture/dev/vN11p.py'
s = open(p, encoding='utf-8').read()
rep = [
    # L1
    ("wh_cut = 3 if (crop == 'WHEAT' and day < 8) else 4",
     "wh_cut = _P['wheat_cut_early'] if (crop == 'WHEAT' and day < 8) else _P['wheat_cut_late']"),
    ("    if 1 <= day <= 16 and 5 <= hour <= 21 and n_owned < _tot_target:",
     "    if 1 <= day <= _P['herd_end_day'] and 5 <= hour <= 21 and n_owned < _tot_target:"),
    ("            if ratio < 0.7 or slope < -0.25: continue",
     "            if ratio < _P['herd_ratio_min'] or slope < _P['herd_slope_min']: continue"),
    ("            k = min(_P['straw_cap'] - straw_have, int(cash // 100), room)",
     "            k = min(_P['straw_cap'] - straw_have, _P['straw_daily'], int(cash // 100), room)"),
    ("        want = min(_P['hands_late'], max(4, -(-n_owned // 3) + max(2, -(-_n_plots // 5)) + 2))",
     "        want = min(_P['hands_late'], max(4, -(-n_owned // 3) + max(2, -(-_n_plots // _P['hands_late_k'])) + 2))"),
    # L2
    ("        pf = 0.0 if press >= 0.85 else (0.5 if press >= 0.6 else 1.0)",
     "        pf = 0.0 if press >= _P['press_zero'] else (0.5 if press >= _P['press_half'] else 1.0)"),
    ("        tf = min(1.0, max(0.0, (28 - day) / 4.0))",
     "        tf = min(1.0, max(0.0, (_P['endgame_day'] + 4 - day) / 4.0))"),
    ("            return have if fac < 1.0 else max(base, have // 2)",
     "            return have if fac < 1.0 else max(base, int(have * _P['sell_cap_k']))"),
    ("        def fl(item): return max(1.0, _FLOOR[item] * _P['floor_scale'] * fac)",
     "        _FLM = {'MILK': _P['floor_milk'], 'WOOL': _P['floor_wool'], 'STRAWBERRY': _P['floor_straw'], 'EGG': _P['floor_egg'], 'MELON': _P['floor_melon'], 'FERTILIZER': _P['floor_fert']}\n        def fl(item): return max(1.0, _FLOOR[item] * _P['floor_scale'] * _FLM.get(item, 1.0) * fac)"),
    ("    feed_tmrw = max(0, unfed_now + n_owned - wheat_have) - feed_today",
     "    feed_tmrw = max(0, unfed_now + int(round(n_owned * _P['feed_buf_k'])) - wheat_have) - feed_today"),
    # L0
    ("    _tgt3 = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + 3)]))",
     "    _tgt3 = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'])]))"),
    ("    labor_fac = 1.0 if n_plots < 5.5 * max(1, n_units - 1) * 0.6 else 0.35",
     "    labor_fac = 1.0 if n_plots < _P['plant_labor_k'] * max(1, n_units - 1) else 0.35"),
    ("    late = 2.0 if hour >= 18 else 1.0",
     "    late = _P['late_k'] if hour >= 18 else 1.0"),
    ("(_V['water'] + 0.3 * pv) * (6.0 if dying else 1.0) * late)",
     "(_V['water'] + 0.3 * pv) * (_P['water_dying_k'] if dying else 1.0) * late)"),
    ("T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (0.9 if yu >= 4 else 0.5))",
     "T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if yu >= 4 else _P['harv_part_k']))"),
    ("T('HARVEST', (x, y), ['HARVEST'], yu * p_prod[sp] * (0.9 if yu >= _MAXH[sp] - 1 else 0.4))",
     "T('HARVEST', (x, y), ['HARVEST'], yu * p_prod[sp] * (_P['harv_full_k'] if yu >= _MAXH[sp] - 1 else _P['harv_part_k'] * 0.8))"),
]
for old, new in rep:
    n = s.count(old)
    if n != 1:
        print('ANCHOR MISMATCH (%d):' % n, old[:80]); sys.exit(1)
    s = s.replace(old, new)
# 默认值追加到 _P(= 现行行为)
m = re.search(r"^_P = (\{.*\})$", s, flags=re.M)
P = eval(m.group(1))
P.update({'wheat_cut_early': 3, 'wheat_cut_late': 4, 'herd_end_day': 16, 'herd_ratio_min': 0.7, 'herd_slope_min': -0.25, 'straw_daily': 40, 'hands_late_k': 5,
          'press_half': 0.6, 'press_zero': 0.85, 'endgame_day': 24, 'sell_cap_k': 0.5,
          'floor_milk': 1.0, 'floor_wool': 1.0, 'floor_straw': 1.0, 'floor_egg': 1.0, 'floor_melon': 1.0, 'floor_fert': 1.0,
          'feed_buf_k': 1.0, 'reserve_days': 3, 'plant_labor_k': 3.3, 'late_k': 2.0, 'water_dying_k': 6.0, 'harv_full_k': 0.9, 'harv_part_k': 0.5})
s = s.replace(m.group(0), '_P = ' + repr(P))
open(p, 'w', encoding='utf-8').write(s)
print('patched vN11p: %d knobs in _P' % len(P))
