# vN12a = vN11p 的派工/几何/棚位不动, 市场一节整体换成「现金优先队列 + 到手即卖」(STRATEGY.md 六.1)
# 用法: python make_vN12a.py  → 写 dev/vN12a.py (并做语法检查)
import re, sys, ast
SRC = '/home/mio/kaggriculture/dev/vN11p.py'; DST = '/home/mio/kaggriculture/dev/vN12a.py'
s = open(SRC, encoding='utf-8').read()
a = s.index('    # ---- 市场: 预算式资本分配 ----')
b = s.index('    # ==== 单位: 统一价值派工(vN10) ====')
NEW = r'''    # ---- 市场: 现金优先队列 + 到手即卖(vN12, STRATEGY.md 六.1) ----
    # F1 霸权家族(65% 席位, 银行中位 $90k)的可复现做法: 优先级清单固定, 现金一到就按清单买, 产品一到就全卖;
    # 不看价、不设地板、不留仓、不算城镇消费. 旧「日程+闸门」执行器装 F1 目标只拿 $32-77k(state_trace 1510000 对照).
    # 引擎: 单步只结算前 10 条; 同步内按下标顺序结算(SELL 先到账后面 BUY 可用); 买单逐件成交钱尽即止.
    sells, buys = [], []
    est = [0.0]
    def _sup_of(farm_tiles):
        c = {'MILK': 0.0, 'WOOL': 0.0, 'EGG': 0.0, 'STRAWBERRY': 0.0, 'WHEAT': 0.0, 'MELON': 0.0, 'FERTILIZER': 0.0}
        for row in farm_tiles:
            for t in row:
                if not isinstance(t, dict): continue
                an = t.get('animal')
                if an == 'COW': c['MILK'] += 1.5; c['FERTILIZER'] += 1
                elif an == 'SHEEP': c['WOOL'] += 4.0 / 3; c['FERTILIZER'] += 1
                elif an == 'GOOSE': c['EGG'] += 2.0; c['FERTILIZER'] += 1
                elif t.get('kind') == 'PLANT':
                    cr = t.get('crop')
                    if cr == 'STRAWBERRY': c['STRAWBERRY'] += 0.8
                    elif cr == 'WHEAT': c['WHEAT'] += 1.0
                    elif cr == 'MELON': c['MELON'] += 0.5
        return c
    _SUP_EARLY = _sup_of(tiles)
    if len(obs['farms']) > 1:
        for k_, v_ in _sup_of(obs['farms'][1 - p]['tiles']).items(): _SUP_EARLY[k_] += v_
    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        if have > 0:
            inv0 = mkinv.get(item, 10000)
            sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + q) for q in range(have))
    own = {'COW': n_cow + shed.get('COW', 0), 'SHEEP': n_sheep + shed.get('SHEEP', 0), 'GOOSE': n_goose + shed.get('GOOSE', 0)}
    for iv in invs:
        for sp in own: own[sp] += iv.get(sp, 0)
    n_owned = own['COW'] + own['SHEEP'] + own['GOOSE']
    wheat_have = shed.get('WHEAT', 0) + sum(iv.get('WHEAT', 0) for iv in invs)
    unfed_now = 0 if day == 0 else sum(1 for a in animals if not a[3])
    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0       # 口粮留仓: 穷时 1 天, 富时 feed_buf_k 天(F1 磁带: d6-8 麦 12-13, 瓜钱到账后 40-55)
    feed_keep = unfed_now + int(round(n_owned * _bufk))
    # 1. 卖出: 除口粮麦与待施肥外全卖; 收官 d29 h20 清仓
    fert_keep = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0
    if day >= 29 and hour >= 20:
        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'FERTILIZER', 'WHEAT'): sell_all(it)
    else:
        for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)
        sell_all('FERTILIZER', fert_keep)
        sw = shed.get('WHEAT', 0) - feed_keep - 2                            # 滞回 +2(无滞回实测 d0 买4卖4震荡 [feed_trace])
        if sw > 0 and hour in (6, 18): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)
    sells.sort(key=lambda o: -o[2])
    cash = money + est[0]
    n_plots_m = n_straw + n_melon + n_wheat + sum(seeds.values())
    # 2. 开局(d0 h0): 参数化, 不走队列
    if day == 0 and hour == 0:
        _o = [['BUY_ANIMAL', 'COW', _P['d0_cows']], ['BUY_ANIMAL', 'SHEEP', _P['d0_sheep']], ['BUY_SEED', 'MELON', _P['d0_melons']],
              ['BUY_SEED', 'WHEAT', _P['d0_wheat']], ['BUY_SEED', 'STRAWBERRY', _P['d0_straw']]]
        buys += [o for o in _o if o[2] > 0]
        cash -= 400 * _P['d0_cows'] + 500 * _P['d0_sheep'] + 80 * _P['d0_melons'] + 10 * _P['d0_wheat'] + 100 * _P['d0_straw']
        n_owned += _P['d0_cows'] + _P['d0_sheep']; own['COW'] += _P['d0_cows']; own['SHEEP'] += _P['d0_sheep']
    # 3. 优先队列(顺序即优先级; 每项 (单, 单价)): 今日饲料 → 雇工 → 地 → 牲畜(参照坡) → 莓(坡) → 瓜(波) → 麦(填空) → 明日口粮
    Q = []
    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * 1.1 + 1.0
    # 今日饲料只认仓内麦: 远处收麦单位手上的麦当天到不了畜栏, 算进供给会让喂食停摆(op_trace d18 未喂 6/14 ⇒ 当夜不产奶且照料奖励作废)
    feed_today = max(0, unfed_now - shed.get('WHEAT', 0))
    if feed_today > 0: Q.append((['BUY_PRODUCT', 'WHEAT', feed_today], p_wheat_buy))
    # 雇工按劳需(F1 磁带: d0 5, d6 8, d8 10, d16+ 12): 动物/3 + 格/hands_late_k + 2, 前 hands_mid_day 天以 hands_early 为顶
    fib = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181, 6765]
    hired = me.get('hires_today', 0)
    need = -(-n_owned // 3) + -(-n_plots_m // _P['hands_late_k']) + 2
    top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else _P['hands_late'])
    want = int(max(min(top, need), 3 if day < 10 else 4))
    if day == 0 and hour == 0: want = int(_P['hands_early'])
    hires = [(['HIRE'], float(fib[min(k, 19)])) for k in range(hired, want)]
    reserve = (20 if hour >= 18 else 0) + 30                                   # 明日首 6 工 $20 + 零头
    # 地: F1 d6 NE(毛钱到账当天), d11 SW
    if day >= _P['land_day1'] and 'NE' not in uq: Q.append((['BUY_LAND', 'NE'], 1000.0))
    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq: Q.append((['BUY_LAND', 'SW'], 2000.0))
    # 莓优先于牲畜的条件: 牛已够 cows_first 只(F1 磁带: d5 牛 4 后莓与牛交替, d8 莓 16 牛 8)
    _straw_first = own['COW'] >= _P['cows_first']
    _Qs = []
    # 牲畜: 牛 → 羊 → 鹅 到各自目标, 总数受参照坡 _HERD_TOT×herd_scale(F1 中位 4/6/8/9/10/12/14/15)约束; 不看店不看价
    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['herd_shift'])]))
    if 1 <= day <= _P['herd_end_day'] and 5 <= hour <= 21:
        slots = max(0, tot_now - n_owned)
        for sp, cost in (('COW', 400.0), ('SHEEP', 500.0), ('GOOSE', 300.0)):
            k = min(slots, max(0, int(_P['cap_' + sp.lower()]) - own[sp]))
            if k > 0: Q.append((['BUY_ANIMAL', sp, k], cost)); slots -= k
    # 莓: 线性坡 (straw_start, straw_s0) → (straw_full_day, straw_cap); F1 中位 d5 4 / d8 16 / d11 30 / d12 34
    straw_have = n_straw + seeds.get('STRAWBERRY', 0)
    # 空地预算 = 空格 − 派工要预留给棚位的格(与派工同一算式) − 已买未种的种子. 早期 NW 只有 24 格可用: 12 瓜+7 麦+4 畜=23,
    # 牛/莓/麦在抢同一批格 ⇒ 不按格预算买种子 = 种子压在包里(econ_trace 1510000 d3-5 麦种 4-5 袋没地种)
    _n_struct_m = len(animals) + len(pastures_empty) + len(coops_empty)
    _tgt3_m = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'] + _P['herd_shift'])]))
    _R_m = max(0, min(int(round(_P['herd_scale'] * max(_HERD_TOT.values()))), _tgt3_m) - _n_struct_m)
    room = max(0, len([c for c in frees if c not in SHED]) - _R_m - sum(seeds.values()))
    if _P['straw_start'] <= day <= 20:
        fd = max(_P['straw_start'] + 1, _P['straw_full_day'])
        tgt = _P['straw_s0'] + (_P['straw_cap'] - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))
        k = min(int(round(tgt)) - straw_have, int(_P['straw_daily']), room)
        if k > 0: (_Qs if _straw_first else Q).append((['BUY_SEED', 'STRAWBERRY', k], 100.0)); room -= k
    if _Qs:   # 莓插到牲畜之前(地/雇工/饲料之后)
        _i = next((i for i, (o, c) in enumerate(Q) if o[0] == 'BUY_ANIMAL'), len(Q)); Q[_i:_i] = _Qs
    # 瓜: d0 一波(开局) + 第二波 melon_wave2_day(F1 d7 +8); d3..melon_day_end 补齐到 melon_cap
    mel_have = n_melon + seeds.get('MELON', 0)
    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:
        k = min(int(_P['melon_cap'] + _P['melon_wave2']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    elif 3 <= day <= _P['melon_day_end'] and mel_have < _P['melon_cap']:
        k = min(int(_P['melon_cap']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    # 麦: 填空地到 wheat_cap(F1 d11+ 13-37 格, 麦 $25 硬地板 = 劳动保底转换器)
    _wcap = _P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])   # F1: 麦 7→3(d5) 4-5(d8-10), SW 地后 13-37
    if 1 <= day <= 27 and n_wheat + seeds.get('WHEAT', 0) < _wcap:
        k = min(int(_wcap) - n_wheat - seeds.get('WHEAT', 0), room)
        if k > 0: Q.append((['BUY_SEED', 'WHEAT', k], 10.0)); room -= k
    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)
    feed_tmrw = max(0, feed_keep - wheat_have - feed_today)
    if feed_tmrw > 0 and hour >= 12: Q.append((['BUY_PRODUCT', 'WHEAT', feed_tmrw], p_wheat_buy))
    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)
    hire_o = []
    for j, (o, c) in enumerate(hires):
        # 前 3 个工($1/$1/$2)不受圈存约束: 零雇工日 = 全场无人浇水, 作物连续未浇即死(vN12f 1600000 d8 实测 h0 → 终局 $13k)
        if cash - c >= (0 if hired + j < 3 else reserve): hire_o.append(o); cash -= c
        else: break
    feed_o, rest_o = [], []
    for o, c in Q:
        if o[0] == 'BUY_LAND':
            if cash - c >= reserve: rest_o.append(o); cash -= c
            continue
        qty = min(o[2], int(max(0.0, cash - reserve) // c))
        if qty <= 0: continue
        o = [o[0], o[1], int(qty)]; cash -= qty * c
        (feed_o if o[0] == 'BUY_PRODUCT' else rest_o).append(o)
    if day == 0 and hour == 0:
        market = (buys + hire_o)[:10]
    else:
        market = (sells + feed_o + hire_o + rest_o)[:10]

'''
s = s[:a] + NEW + s[b:]
m = re.search(r"^_P = (\{.*\})$", s, flags=re.M)
P = eval(m.group(1))
P.update({'straw_s0': 4, 'straw_full_day': 12, 'rich_cash': 5000, 'cows_first': 4, 'fert_melon_from': 0, 'wheat_cap_early': 7})
P['plant_labor_k'] = 6.0   # 劳力闸: 12 单位 × 24 步 = 288 单位步/日, F1 56 格 + 13 畜照常运转; 旧 3.3 把麦挡在 7-15 格(autopsy 1600000)
# 瓜施肥从第几天起(F1 60 瓜/12 株 = 5/株 ⇒ 早期肥几乎全卖不施瓜; 复刻用 99)
s = s.replace("if 5 <= age <= 9 and fu < day and t.get('yield_units', 0) < 6: crops_fert.append((x, y))", "if 5 <= age <= 9 and fu < day and t.get('yield_units', 0) + (10 - age) < 6 and day >= _P['fert_melon_from']: crops_fert.append((x, y))")
assert "_P['fert_melon_from']" in s
s = s.replace("T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_straw, need='FERT')", "T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_straw * 2.0 - p_fert, need='FERT')")
s = s.replace("T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_melon * 0.6, need='FERT')", "T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_melon * 0.6 - p_fert, need='FERT')")
assert s.count('- p_fert, need=') == 2
s = '# vN12a: vN11p 派工/几何不动, 市场一节 = 现金优先队列 + 到手即卖(tools/make_vN12a.py 生成; 见 STRATEGY.md 六)\n' + s

# ===== 引擎精确作物机制(0903 凌晨, op_trace 同图对照: 我们 54 浇/日 vs 磁带 42, 却欠收肥 12/欠照料 10) =====
# [引擎 WATER L430-443]: 非持续作物只在 age∈[(max_yield_day+1)//2, max_yield_day] 浇水才加产(+1, 施肥 +2); 麦窗 2-4, 瓜窗 6-12
# [引擎 _daily_refresh_plants L777-808]: 莓夜里在 (age-9)%2==0 且 age>=9 产出(+1, 当日浇且施肥 +2, 最多 4 次); 浇水另一作用只有保命(连续 2 天未浇成草)
REPS = [
 # 扫描: 麦 age<=4 都可浇(窗含 4), 收割 = age>=5 或 (age==4 且今日已浇); 瓜收割日可搜
 ("                        if age >= 10: crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):",
  "                        if age >= _P['melon_harvest_age']: crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):"),
 ("                        wh_cut = _P['wheat_cut_early'] if (crop == 'WHEAT' and day < 8) else _P['wheat_cut_late']\n                        if age >= wh_cut: crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):",
  "                        wh_cut = _P['wheat_cut_early'] if (crop == 'WHEAT' and day < 8) else _P['wheat_cut_late']\n                        if age >= wh_cut + 1 or (age >= wh_cut and t.get('watered_today', False)): crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):"),
 # 派工: 浇水估值按引擎(保命 / 加产窗 / 莓施肥产出夜), 不再对每株莓天天浇
 ("                    if not t.get('watered_today', False) and not (crop == 'MELON' and age >= 10) and not (crop == 'WHEAT' and age >= 4):\n                        # 浇水 = 保株(连续 2 个未浇日即死) + 当日施肥加成生效; 新种/已欠一日 ⇒ 今晚必死\n                        dying = (age <= 0) or (cu >= 1)\n                        T('WATER', (x, y), ['WATER'], (_V['water'] + 0.3 * pv) * (_P['water_dying_k'] if dying else 1.0) * late)",
  "                    fu = t.get('fertilized_until_day', -1)\n                    if not t.get('watered_today', False) and not (crop == 'MELON' and age >= _P['melon_harvest_age']) and not (crop == 'WHEAT' and age >= 5):\n                        dying = (age <= 0) or (cu >= 1)          # 新种当日/已欠一日: 今晚不浇成草 [引擎 cu 初值 1, >=2 成草]\n                        if dying: wv = (_V['water'] + 0.3 * pv) * _P['water_dying_k']\n                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1\n                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']\n                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']\n                        else: wv = _V['water']\n                        T('WATER', (x, y), ['WATER'], wv * late)"),
 ("                    elif crop == 'MELON' and age >= 10:\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)\n                    elif crop == 'WHEAT' and age >= (3 if day < 8 else 4):\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_wheat * 0.8)\n                    fu = t.get('fertilized_until_day', -1)",
  "                    elif crop == 'MELON' and age >= _P['melon_harvest_age']:\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)\n                    elif crop == 'WHEAT' and (age >= 5 or (age >= 4 and t.get('watered_today', False))):\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_wheat * 0.8)"),
 # 麦施肥: 窗 2-4 内一次肥让三次浇水各 +2 ⇒ 3→6 件; 值 = 3×麦价 − 肥价(为正才做)
 ("                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6:",
  "                    elif crop == 'WHEAT' and 1 <= age <= 3 and fu < day and 3.0 * p_wheat - p_fert > 0:\n                        T('FERTILIZE', (x, y), ['FERTILIZE'], (3.0 * p_wheat - p_fert) * _P['wheat_fert_k'], need='FERT')\n                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6:"),
 # 扫描侧: 麦施肥候选进 crops_fert(供肥料留仓/取肥计数)
 ("                        if age >= wh_cut + 1 or (age >= wh_cut and t.get('watered_today', False)): crops_harvest.append((x, y))",
  "                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0: crops_fert.append((x, y))\n                        if age >= wh_cut + 1 or (age >= wh_cut and t.get('watered_today', False)): crops_harvest.append((x, y))"),
]
for a_, b_ in REPS:
    assert s.count(a_) == 1, ('ANCHOR', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'melon_harvest_age': 10, 'water_idle_k': 0.1, 'wheat_fert_k': 1.0, 'wheat_cut_late': 4})

# ===== 拍卖效用 = 每步价值(固定步数预算下的正确排序; 旧「价值 − 21.5×步数」让单位为大任务远走、近处的麦不浇: op_trace 213 步/98 动 vs 磁带 136/128) =====
REPS2 = [
 ("        cw = _V['walk']", "        cw = _V['walk']; cwk = _V['walk'] / 20.0   # 每步折价系数(1 步 ≈ 一个动作机会)"),
 ("            opts.append((x['val'] - cw * d + bonus, d, ('task', ti, tile)))", "            opts.append(((x['val'] + bonus) / (1.0 + cwk * d), d, ('task', ti, tile)))"),
 ("                    opts.append((_V['place'] - cw * dist(u, tt), dist(u, tt), ('place', sp, tt)))", "                    opts.append((_V['place'] / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('place', sp, tt)))"),
 ("            opts.append((_V['fetch'] - cw * ds, ds, ('pickup_animal', 'P', sh)))", "            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'P', sh)))"),
 ("            opts.append((_V['fetch'] - cw * ds, ds, ('pickup_animal', 'C', sh)))", "            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'C', sh)))"),
 ("            opts.append((_V['feed'] * k * 0.9 - cw * ds, ds, ('pickup', 'WHEAT', k, sh)))", "            opts.append((_V['feed'] * k * 0.9 / (1.0 + cwk * ds), ds, ('pickup', 'WHEAT', k, sh)))"),
 ("            opts.append((_V['fert_k'] * p_straw * k * 0.7 - cw * ds, ds, ('pickup', 'FERTILIZER', k, sh)))", "            opts.append((_V['fert_k'] * p_straw * k * 0.7 / (1.0 + cwk * ds), ds, ('pickup', 'FERTILIZER', k, sh)))"),
 ("            opts.append((cv * liq - cw * ds, ds, ('drop', sh)))", "            opts.append((cv * liq / (1.0 + cwk * ds), ds, ('drop', sh)))"),
 ("                    opts.append((base * labor_fac - cw * dist(u, tt), dist(u, tt), ('plant', crop, tt)))", "                    opts.append((base * labor_fac / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('plant', crop, tt)))"),
]
for a_, b_ in REPS2:
    assert s.count(a_) == 1, ('ANCHOR2', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
assert ' - cw * ' not in s, 'leftover linear walk cost'


# ===== 取料按「净需求」(欠的 − 全体单位手上已有), 麦施肥不占肥料留仓 =====
REPS3 = [
 ("    crops_unwatered, crops_harvest, crops_fert, weeds, frees = [], [], [], [], []",
  "    crops_unwatered, crops_harvest, crops_fert, weeds, frees = [], [], [], [], []\n    wheat_fert = []   # 麦施肥候选: 不进 crops_fert(那个数决定肥料留仓), 只用手上的肥顺手施"),
 ("                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0: crops_fert.append((x, y))",
  "                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0: wheat_fert.append((x, y))"),
 ("        if day > 0 and pools['WHEAT'] > 0 and unfed_total > 0 and inv_.get('WHEAT', 0) == 0:\n            k = min(_V['wheat_k'], unfed_total, pools['WHEAT'])",
  "        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of); _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)\n        if day > 0 and pools['WHEAT'] > 0 and unfed_total - _carried_wheat > 0 and inv_.get('WHEAT', 0) == 0:\n            k = min(_V['wheat_k'], unfed_total - _carried_wheat, pools['WHEAT'])"),
 ("        if pools['FERT'] > 0 and due_total > 0 and inv_.get('FERTILIZER', 0) == 0:\n            k = min(_V['fert_take'], due_total, pools['FERT'])\n            opts.append((_V['fert_k'] * p_straw * k * 0.7 / (1.0 + cwk * ds), ds, ('pickup', 'FERTILIZER', k, sh)))",
  "        if pools['FERT'] > 0 and due_total - _carried_fert > 0 and inv_.get('FERTILIZER', 0) == 0:\n            k = min(_V['fert_take'], due_total - _carried_fert, pools['FERT'])\n            # 每件肥的净值 = 施肥收益(莓 +1 件/产出夜) − 肥本身卖价; 旧值 fert_k×莓价×k 把取肥抬到 00+ ⇒ 单位在仓边反复取/放(op_trace 取 19-39/日)\n            opts.append((max(0.0, _V['fert_k'] * p_straw * 2.0 - p_fert) * k * 0.7 / (1.0 + cwk * ds), ds, ('pickup', 'FERTILIZER', k, sh)))"),
]
for a_, b_ in REPS3:
    assert s.count(a_) == 1, ('ANCHOR3', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P['wheat_fert_k'] = 1.0

# ===== 估值参考价 = max(现价, 今晨价): 对手成批倾销把奶/毛小时价砸到 -24, 派工按砸穿价放弃照料/收获(op_trace d18-22 未照 13-14) =====
REPS4 = [
 ("    px = lambda it, d: float(mkpx.get(it, d))\n    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25)",
  "    def px(it, d):\n        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it)\n        return max(now, float(h_[-1][1])) if h_ else now   # hist[-1] = 今日首小时价(对手倾销前)\n    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25)"),
]
for a_, b_ in REPS4:
    assert s.count(a_) == 1, ('ANCHOR4', s.count(a_), a_[:90])
    s = s.replace(a_, b_)

# ===== 取/放死循环 + 同格连做 (walk_audit 1510000 d20: u0 整天 PI DR PI DR ×11; 磁带 FEED→CARE→COLLECT 同格连做, 照料/收肥走步 0.0) =====
REPS5 = [
 ("                                     'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat, 'FERTILIZER': p_fert}.get(k, 0) for k in _PRODUCTS)",
  "                                     'STRAWBERRY': p_straw, 'MELON': p_melon}.get(k, 0) for k in _PRODUCTS)   # 麦/肥是投入品: 取来是为了喂/施, 不计入「该放回仓」的价值(否则仓边 取→放→取 死循环)"),
 ("            bonus = _V['stick'] if _LAST.get(ui) == (x['kind'], tile) else 0.0",
  "            bonus = _V['stick'] if (_LAST.get(ui) and _LAST[ui][1] == tile) else 0.0   # 同一格连做(喂→照料→收肥), 不限种类"),
]
for a_, b_ in REPS5:
    assert s.count(a_) == 1, ('ANCHOR5', s.count(a_), a_[:90])
    s = s.replace(a_, b_)

# ===== 夜间溢仓 (引擎 _drop_inventories_to_shed: 超 100 直接丢; 实测 1510000 d15-25 每夜丢 6-66 件, 磁带 ≤12): 放回估值随负载/傍晚升到全值 =====
REPS6 = [
 ("    def carried_value(inv_):\n        return sum(inv_.get(k, 0) * {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'],\n                                     'STRAWBERRY': p_straw, 'MELON': p_melon}.get(k, 0) for k in _PRODUCTS)",
  "    def carried_value(inv_):\n        # 麦/肥只在「已无喂食/施肥需求」时算可交付(否则取来的投入品会被当成该放回的货, 仓边取放死循环)\n        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon}\n        if unfed_total == 0: pv_['WHEAT'] = p_wheat\n        if due_total == 0: pv_['FERTILIZER'] = p_fert\n        return sum(inv_.get(k, 0) * pv_.get(k, 0) for k in _PRODUCTS), sum(inv_.get(k, 0) for k in pv_)"),
 ("        cv = carried_value(inv_)\n        if cv > 0:\n            liq = _V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0)",
  "        cv, n_car = carried_value(inv_)\n        if cv > 0:\n            # 放回系数: 平时 drop_k; 背上 ≥ drop_full_n 件或傍晚 ≥ drop_eve_h 时升到 1.0(夜里进仓超 100 即丢, 白天不送到仓 = 白干)\n            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), min(1.0, n_car / float(_P['drop_full_n'])), 1.0 if hour >= _P['drop_eve_h'] else 0.0)"),
]
for a_, b_ in REPS6:
    assert s.count(a_) == 1, ('ANCHOR6', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'drop_full_n': 10, 'drop_eve_h': 18})

# ===== 莓补种截止日可搜(F1 d18-26 每日补 6-12 株, 我们 d20 后不补: 同局莓 198 vs 333) =====
a7 = "    if _P['straw_start'] <= day <= 20:"
assert s.count(a7) == 1
s = s.replace(a7, "    if _P['straw_start'] <= day <= _P['straw_end_day']:")
P['straw_end_day'] = 20

# ===== 可测模式旋钮: 莓施肥定时(age 9-10 / 13-14 各一次, 每次覆盖两个产出夜) · 麦到 age 4 无条件收(磁带 4 天一轮, 186 次种 vs 我们 86) =====
REPS8 = [
 ("                    if crop == 'STRAWBERRY' and 8 <= age <= 15 and fu < day:",
  "                    if crop == 'STRAWBERRY' and fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)):"),
 ("                        if 8 <= age <= 15 and fu < day: crops_fert.append((x, y))",
  "                        if fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)): crops_fert.append((x, y))"),
 ("                    elif crop == 'WHEAT' and (age >= 5 or (age >= 4 and t.get('watered_today', False))):",
  "                    elif crop == 'WHEAT' and (age >= 5 or (age >= 4 and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1))):"),
 ("                        if age >= wh_cut + 1 or (age >= wh_cut and t.get('watered_today', False)): crops_harvest.append((x, y))",
  "                        if age >= wh_cut + 1 or (age >= wh_cut and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1)): crops_harvest.append((x, y))"),
]
for a_, b_ in REPS8:
    assert s.count(a_) == 1, ('ANCHOR8', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'straw_fert_mode': 0, 'wheat_harvest_mode': 0})

# ===== 麦按产量收割: 施肥后每次浇水 +2, 2 次浇水就 4 件 ⇒ 到 yu≥wheat_yu_cut 即收, 轮次从 6 天缩到 3-4 天(磁带 186 次种 vs 我们 107) =====
REPS9 = [
 ("                    elif crop == 'WHEAT' and (age >= 5 or (age >= 4 and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1))):",
  "                    elif crop == 'WHEAT' and (age >= 5 or yu >= _P['wheat_yu_cut'] or (age >= 4 and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1))):"),
 ("                        if age >= wh_cut + 1 or (age >= wh_cut and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1)): crops_harvest.append((x, y))",
  "                        if age >= wh_cut + 1 or t.get('yield_units', 0) >= _P['wheat_yu_cut'] or (age >= wh_cut and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1)): crops_harvest.append((x, y))"),
]
for a_, b_ in REPS9:
    assert s.count(a_) == 1, ('ANCHOR9', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'wheat_yu_cut': 99})

# ===== 分区亲和(全局 走步/动作 1.54 vs 磁带 1.00; 单位每小时被全局重派, 在稀疏任务间来回走): 每小时按任务密度把单位配到象限, 出区任务打折 zone_k =====
REPS10 = [
 ("    def unit_options(ui, inv_):",
  "    # 象限 = (x>=5, y>=5); 各区任务数 → 应配单位数; 单位按到区中心距离贪心配区; 本区还有任务时出区任务效用 × zone_k\n    _zone = lambda t: (t[0] >= 5, t[1] >= 5)\n    _zcnt = {}\n    for x in tasks:\n        if x.get('tile') is not None: _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1\n    _home = {}\n    if _P['zone_k'] < 1.0 and _zcnt:\n        _tot = float(sum(_zcnt.values())); _quota = {z: max(1, int(round(n_units * c / _tot))) for z, c in _zcnt.items()}\n        _cent = {z: (7 if z[0] else 2, 7 if z[1] else 2) for z in _zcnt}\n        _left = set(range(n_units))\n        for z in sorted(_zcnt, key=lambda z: -_zcnt[z]):\n            for _ in range(_quota[z]):\n                if not _left: break\n                ui_ = min(_left, key=lambda i: abs(units[i][0] - _cent[z][0]) + abs(units[i][1] - _cent[z][1])); _home[ui_] = z; _left.discard(ui_)\n    def _zf(ui, tile):\n        h = _home.get(ui)\n        return 1.0 if (h is None or tile is None or _zone(tile) == h or _zcnt.get(h, 0) == 0) else _P['zone_k']\n    def unit_options(ui, inv_):"),
 ("            opts.append(((x['val'] + bonus) / (1.0 + cwk * d), d, ('task', ti, tile)))",
  "            opts.append(((x['val'] + bonus) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"),
]
for a_, b_ in REPS10:
    assert s.count(a_) == 1, ('ANCHOR10', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'zone_k': 1.0})

# ===== 夜间清仓(磁带 h23 仓 1-10, 夜里自动入仓 ≤100 不丢; 我们 h23 仓压着 25-51 件口粮/肥储备 ⇒ 每夜丢 40): h≥night_clear_h 肥储备 0、麦只留明晨口粮; 明日口粮改早晨买 =====
REPS11 = [
 ("    fert_keep = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0",
  "    fert_keep = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0\n    if _P['night_clear'] and hour >= _P['night_clear_h']: fert_keep = 0; feed_keep = n_owned"),
 ("    if feed_tmrw > 0 and hour >= 12: Q.append((['BUY_PRODUCT', 'WHEAT', feed_tmrw], p_wheat_buy))",
  "    if feed_tmrw > 0 and ((hour >= 12) if not _P['night_clear'] else (hour <= 4)): Q.append((['BUY_PRODUCT', 'WHEAT', feed_tmrw], p_wheat_buy))"),
]
for a_, b_ in REPS11:
    assert s.count(a_) == 1, ('ANCHOR11', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'night_clear': 0, 'night_clear_h': 20})

# ===== 麦施肥起始日(早期肥 $90-100 是主现金流: econ_trace d3-9 我们卖肥 23 件 vs 磁带 55; 早期把肥施进麦里换 2-4 件 $27 的麦 = 亏时间价值) =====
REPS12 = [
 ("                    elif crop == 'WHEAT' and 1 <= age <= 3 and fu < day and 3.0 * p_wheat - p_fert > 0:",
  "                    elif crop == 'WHEAT' and 1 <= age <= 3 and fu < day and 3.0 * p_wheat - p_fert > 0 and day >= _P['wheat_fert_from']:"),
 ("                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0: wheat_fert.append((x, y))",
  "                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))"),
]
for a_, b_ in REPS12:
    assert s.count(a_) == 1, ('ANCHOR12', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'wheat_fert_from': 0})

# ===== yield_audit 1520000: 我们欠照料 140/360 动物日(磁带 18/324); 麦 118 轮 vs 161 轮; 羊 d12-14 才到位(磁带 d7-10) =====
REPS13 = [
 # 同格连做: 加法粘性 $29 在 $100-300 的任务前不起作用 → 可选乘法
 ("            bonus = _V['stick'] if (_LAST.get(ui) and _LAST[ui][1] == tile) else 0.0   # 同一格连做(喂→照料→收肥), 不限种类\n            opts.append(((x['val'] + bonus) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))",
  "            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)\n            bonus = _V['stick'] if _same else 0.0   # 同一格连做(喂→照料→收肥), 不限种类\n            opts.append(((x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"),
 # 照料估值地板: 照料 = 下次产出 +1 件(引擎 pending_care_bonus), 死市里现价 $30-50 让它排不上; 磁带照料 94% 仍胜
 ("                        T('CARE', (x, y), ['CARE'], _V['care_k'] * p_prod[sp] * late)",
  "                        T('CARE', (x, y), ['CARE'], max(_V['care_k'] * p_prod[sp], _P['care_min']) * late)"),
 # 牲畜按填充率交替买(牛/羊/鹅 own/cap 最低者先), 而非牛满再羊
 ("        for sp, cost in (('COW', 400.0), ('SHEEP', 500.0), ('GOOSE', 300.0)):\n            k = min(slots, max(0, int(_P['cap_' + sp.lower()]) - own[sp]))\n            if k > 0: Q.append((['BUY_ANIMAL', sp, k], cost)); slots -= k",
  "        _order = [('COW', 400.0), ('SHEEP', 500.0), ('GOOSE', 300.0)]\n        if _P['herd_interleave']:\n            _order = sorted(_order, key=lambda sc: (own[sc[0]] / max(1.0, float(_P['cap_' + sc[0].lower()])) if _P['cap_' + sc[0].lower()] > 0 else 9.0))\n            for sp, cost in _order:\n                if slots <= 0: break\n                if own[sp] < int(_P['cap_' + sp.lower()]): Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1\n            _order = []\n        for sp, cost in _order:\n            k = min(slots, max(0, int(_P['cap_' + sp.lower()]) - own[sp]))\n            if k > 0: Q.append((['BUY_ANIMAL', sp, k], cost)); slots -= k"),
 # 麦种提前备: 为 age>=2 的麦格预购种子, 收完当小时就能补种(磁带 161 轮 vs 我们 118)
 ("    if 1 <= day <= 27 and n_wheat + seeds.get('WHEAT', 0) < _wcap:\n        k = min(int(_wcap) - n_wheat - seeds.get('WHEAT', 0), room)",
  "    _ahead = sum(1 for (x_, y_) in crops_harvest if isinstance(tiles[y_][x_], dict) and tiles[y_][x_].get('crop') == 'WHEAT') if _P['wheat_seed_ahead'] else 0\n    if 1 <= day <= 27 and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:\n        k = min(int(_wcap) + _ahead - n_wheat - seeds.get('WHEAT', 0), room + _ahead)"),
]
for a_, b_ in REPS13:
    assert s.count(a_) == 1, ('ANCHOR13', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'stick_mult': 1.0, 'care_min': 0.0, 'herd_interleave': 0, 'wheat_seed_ahead': 0})

# ===== 放回估值只在「今夜真会溢仓」时升到全值(旧: 背 ≥10 件即全值 ⇒ 背 20 莓 = $4000 任务, 单位全成搬运工, $30-80 的照料/收肥永远排不上; 加人也没用: hl12/13 −3~5k) =====
REPS14 = [
 ("            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), min(1.0, n_car / float(_P['drop_full_n'])), 1.0 if hour >= _P['drop_eve_h'] else 0.0)",
  "            _load = sum(shed.values()) + sum(sum(v for k, v in iv.items()) for iv in invs)   # 现在仓内 + 全体背上 = 今夜入仓量(下限)\n            _risk = (_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or hour >= _P['drop_eve_h']\n            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if hour >= _P['drop_eve_h'] else 0.0)"),
]
for a_, b_ in REPS14:
    assert s.count(a_) == 1, ('ANCHOR14', s.count(a_), a_[:90])
    s = s.replace(a_, b_)
P.update({'drop_risk_frac': 0.0, 'drop_risk_h': 0}); P['drop_eve_h'] = 18   # 默认 = 旧行为(总是按负载升值); 风险门用 0.8/12/20

# ===== 派工决策转储(排障用, 环境变量 DISPATCH_DEBUG="18:8,18:14"): 每小时各单位选了什么, 以及没人接的照料/收肥任务 =====
OLD15 = "    for ui in range(n_units):\n        if ops[ui] is None: ops[ui] = ['PASS']"
NEW15 = "    for ui in range(n_units):\n        if ops[ui] is None: ops[ui] = ['PASS']\n    if _DBG and ('%d:%d' % (day, hour)) in _DBG:\n        import sys as _sys\n        print('--- DISPATCH d%d h%d units=%d tasks=%d ---' % (day, hour, n_units, len(tasks)), file=_sys.stderr)\n        for ui in range(n_units):\n            print('  u%-2d @%s -> %s last=%s' % (ui, units[ui], ops[ui], _LAST.get(ui)), file=_sys.stderr)\n        _left = [x for x in tasks if not x.get('taken') and x['kind'] in ('CARE', 'COLLECT_FERTILIZER', 'FEED')]\n        for x in _left[:12]:\n            _d = min(abs(units[i][0] - x['tile'][0]) + abs(units[i][1] - x['tile'][1]) for i in range(n_units))\n            print('  未接 %s @%s val=%.0f 最近单位距离 %d' % (x['kind'], x['tile'], x['val'], _d), file=_sys.stderr)\n        print('  任务估值样本: ' + ' '.join('%s:%.0f' % (x['kind'][:5], x['val']) for x in tasks[:40]), file=_sys.stderr)"
assert s.count(OLD15) == 1, ('ANCHOR15', s.count(OLD15))
s = s.replace(OLD15, NEW15)
s = s.replace('_LAST = {}', '_LAST = {}' + chr(10) + 'import os as _os' + chr(10) + "_DBG = set((_os.environ.get('DISPATCH_DEBUG') or '').split(',')) - {''}", 1)
assert '_DBG = set' in s
# ===== 参考价模式 + 收肥易腐项(派工转储 1520000 d18: 照料 val 4-9 / 收肥 55 输给 7 步外的 224 收获) =====
OLD16 = ["    def px(it, d):\n        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it)\n        return max(now, float(h_[-1][1])) if h_ else now   # hist[-1] = 今日首小时价(对手倾销前)", "    for it, pp in mkpx.items():\n        h_ = _PX['hist'].setdefault(it, [])\n        if not h_ or h_[-1][0] != day: h_.append((day, float(pp)))", "                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']))"]
NEW16 = ["    def px(it, d):\n        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35\n        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it); hh = _PX['hh'].get(it) or []\n        m24 = (sum(hh[-24:]) / len(hh[-24:])) if hh else now\n        mode = _P['ref_px_mode']\n        if mode == 1: return m24\n        if mode == 2: return max(now, m24)\n        return max(now, float(h_[-1][1])) if h_ else now", "    for it, pp in mkpx.items():\n        h_ = _PX['hist'].setdefault(it, [])\n        if not h_ or h_[-1][0] != day: h_.append((day, float(pp)))\n        _PX.setdefault('hh', {}).setdefault(it, []).append(float(pp))\n        if len(_PX['hh'][it]) > 48: del _PX['hh'][it][:-48]", "                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']) * (1.0 + _P['collect_perish_k']))   # 今天不收 = 明天那件没了(fertilizer_available 不累积)"]
for a_, b_ in zip(OLD16, NEW16):
    assert s.count(a_) == 1, ('ANCHOR16', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
s = s.replace("_PX = {'hist': {}}", "_PX = {'hist': {}, 'hh': {}}", 1)
P.update({'ref_px_mode': 0, 'collect_perish_k': 0.0})
# ===== 够不着不派 + 麦窗浇水系数(探针: 麦种下即 yu=1, age3 收 3 件; 农夫每天 h0 回 (4,4)) =====
OLD17 = ['            d = dist(u, tile)\n            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)', "                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']"]
NEW17 = ["            d = dist(u, tile)\n            if _P['reach_gate'] and d > 23 - hour: continue   # 今天走不到(单位每天 h0 回仓位; 整局 647 步走到半路天黑)\n            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)", "                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat * _P['wheat_water_k'] if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']   # 种下即 1 件, 窗内每浇 +1; 早一天凑够 3 件 = 早一天换轮 [探针 0903]"]
for a_, b_ in zip(OLD17, NEW17):
    assert s.count(a_) == 1, ('ANCHOR17', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'reach_gate': 0, 'wheat_water_k': 1.0})
# ===== 瓜施肥派工侧门(fix_reps18) =====
OLD18 = "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6:"
NEW18 = "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:   # 派工侧同样受日期门与「靠浇水到不了 6」约束(早期真账: d5-7 12 件 $95 的肥进了瓜)"
assert s.count(OLD18) == 1, ('ANCHOR18', s.count(OLD18))
s = s.replace(OLD18, NEW18)
# ===== 莓产出夜前满值收(fix_reps19) =====
OLD19 = "                    if crop == 'STRAWBERRY' and yu > 0:\n                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if yu >= 4 else _P['harv_part_k']))"
NEW19 = "                    if crop == 'STRAWBERRY' and yu > 0:\n                        # 莓持有上限 4 [引擎 max_yield]: 今夜产出(age-9 偶数, 前 4 次)会把 yu+1/+2 截断 ⇒ 产出夜前满值收(可搜: straw_cap_harvest)\n                        _prod_tonight = (age >= 9 and (age - 9) % 2 == 0 and (age - 9) // 2 < 4)\n                        _cap_risk = _P['straw_cap_harvest'] and _prod_tonight and yu + (2 if fu >= day else 1) > 4\n                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if (yu >= 4 or _cap_risk) else _P['harv_part_k']))"
assert s.count(OLD19) == 1, ('ANCHOR19', s.count(OLD19))
s = s.replace(OLD19, NEW19)
P.update({'straw_cap_harvest': 0})
# ===== 卖出节拍旋钮(fix_reps20) =====
OLD20 = "        for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)\n        sell_all('FERTILIZER', fert_keep)"
NEW20 = "        # 卖出节拍(可搜): sell_every=1 每小时全卖(现行); 否则只在 hour % sell_every == sell_every-1 或 h23 卖成品(磁带 = h23 成批; 价格在白天由城镇消费恢复)\n        _sell_now = (_P['sell_every'] <= 1) or (hour % int(_P['sell_every']) == int(_P['sell_every']) - 1) or hour >= 23\n        if _sell_now:\n            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)\n            sell_all('FERTILIZER', fert_keep)"
assert s.count(OLD20) == 1, ('ANCHOR20', s.count(OLD20))
s = s.replace(OLD20, NEW20)
P.update({'sell_every': 1})
# ===== 喂食洞(天梯回放 104851024/104852702: 手上麦 20-50 而未喂 9-10)(fix_reps21) =====
OLD21 = ["        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of); _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)", "                        T('FEED', (x, y), ['FEED'], (_V['feed'] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late, need='WHEAT')"]
NEW21 = ["        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0; _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)   # 天梯回放: 收麦单位手上 20-50 麦, 喂食单位取不到 ⇒ 未喂 9-10/夜", "                        T('FEED', (x, y), ['FEED'], (_V['feed'] + _P['feed_bonus_k'] * p_prod[sp] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late * (_P['feed_eve_k'] if hour >= _P['feed_eve_h'] else 1.0), need='WHEAT')   # 未喂一天 = 当天照料奖励作废 + 次日逃跑风险"]
for a_, b_ in zip(OLD21, NEW21):
    assert s.count(a_) == 1, ('ANCHOR21', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'feed_net_carried': 1, 'feed_bonus_k': 0.0, 'feed_eve_k': 1.0, 'feed_eve_h': 16})
# ===== 莓施肥精确到 age 9/13 + 第四象限(fix_reps22, v48 同城对照) =====
OLD22 = ["                    if crop == 'STRAWBERRY' and fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)):\n                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_straw * 2.0 - p_fert, need='FERT')", "                        if fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)): crops_fert.append((x, y))", "    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq: Q.append((['BUY_LAND', 'SW'], 2000.0))"]
NEW22 = ["                    _sfm = _P['straw_fert_mode']\n                    _sf_ok = (8 <= age <= 15) if _sfm == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm == 1 else (age in (9, 13) or (age in (10, 14) and fu < day - 1)))\n                    if crop == 'STRAWBERRY' and fu < day and _sf_ok:\n                        # v48 同城对照: 产出夜 浇+肥 覆盖 97% → 8 件/株; 我们 62% → 6.35 件/株. 每次施肥覆盖两个产出夜 = +2 件\n                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * (_P['straw_fert_val_k'] if _sfm == 2 else 1.0)) - p_fert, need='FERT')", "                        _sfm2 = _P['straw_fert_mode']\n                        if fu < day and ((8 <= age <= 15) if _sfm2 == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm2 == 1 else (age in (9, 13) or (age in (10, 14) and fu < day - 1)))): crops_fert.append((x, y))", "    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq: Q.append((['BUY_LAND', 'SW'], 2000.0))\n    elif day >= _P['land_day3'] and 'SW' in uq and 'SE' not in uq: Q.append((['BUY_LAND', 'SE'], 4000.0))   # 第四象限: 多 25 格 = 麦/莓的格·天"]
for a_, b_ in zip(OLD22, NEW22):
    assert s.count(a_) == 1, ('ANCHOR22', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'land_day3': 99, 'straw_fert_val_k': 1.0})
# ===== 肥料留仓前瞻(fix_reps23) =====
OLD23 = "    fert_keep = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0"
NEW23 = "    # 肥料留仓 = 今日待施 + 明日将到 age 9/13 的莓(fert_lookahead) + 常数; 产出夜分类(1560000 vs v48): 28 夜「浇了未施肥」且当日有肥, 施肥动作 17/52 晚了一天\n    _tmrw_fert = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0\n    fert_keep = (len(crops_fert) + _tmrw_fert + _P['fert_res']) if 8 <= day <= _P['fert_keep_last'] else 0"
assert s.count(OLD23) == 1, ('ANCHOR23', s.count(OLD23))
s = s.replace(OLD23, NEW23)
P.update({'fert_lookahead': 0})
# ===== 放回: 个体化最后出发时刻 + 够不着门(fix_reps24) =====
OLD24 = ["            _risk = (_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or hour >= _P['drop_eve_h']", "            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if hour >= _P['drop_eve_h'] else 0.0)"]
NEW24 = ["            # 傍晚放回按「最后出发时刻」个体化: 到仓 ds 步 + 1 步放, 必须在 h23 前完成; 够不着今天就不再奔仓(自审: h20 后走步 596/局, 夜丢 108 件 $9.5k/局)\n            _dl_ = int(_P['end_drop_dl']) if day >= 29 else 23\n            _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']) if _P['drop_eve_mode'] else (hour >= _P['drop_eve_h'])\n            _reachable = (hour + ds + 1 <= _dl_) if _P['drop_eve_mode'] else True\n            if _P['end_drop_mode'] and day >= 29:\n                _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']); _reachable = (hour + ds + 1 <= _dl_)\n            _risk = ((_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or _last_chance) and _reachable", "            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if (_last_chance and _reachable) else 0.0)"]
for a_, b_ in zip(OLD24, NEW24):
    assert s.count(a_) == 1, ('ANCHOR24', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'drop_eve_mode': 0, 'drop_eve_margin': 0})
# ===== 店感知畜群上限(fix_reps25) =====
OLD25 = ["    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['herd_shift'])]))", "            for sp, cost in _order:\n                if slots <= 0: break\n                if own[sp] < int(_P['cap_' + sp.lower()]): Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1", "        for sp, cost in _order:\n            k = min(slots, max(0, int(_P['cap_' + sp.lower()]) - own[sp]))", "            _order = sorted(_order, key=lambda sc: (own[sc[0]] / max(1.0, float(_P['cap_' + sc[0].lower()])) if _P['cap_' + sc[0].lower()] > 0 else 9.0))"]
NEW25 = ["    # 店感知畜群上限(可搜, 默认关): 我方奶 22%/毛 26% 的件数卖在 $15 以下(边际≈0), 而每头畜吃麦+占劬力. 上限 = base + k × 已开该品店数(d3/6/9 抽店后才可见)\n    _capw = {'COW': int(_P['cap_cow']), 'SHEEP': int(_P['cap_sheep']), 'GOOSE': int(_P['cap_goose'])}\n    if _P['herd_shop_mode']:\n        _shops_now = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n        _n_milk = sum(1 for s_ in _shops_now if s_ in ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')); _n_yarn = sum(1 for s_ in _shops_now if s_ == 'YARN_STORE'); _n_egg = sum(1 for s_ in _shops_now if s_ in ('BAKERY', 'BRUNCH_SPOT'))\n        _capw['COW'] = min(_capw['COW'], int(_P['herd_shop_base'] + _P['herd_shop_k'] * _n_milk))\n        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))\n    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['herd_shift'])]))", "            for sp, cost in _order:\n                if slots <= 0: break\n                if own[sp] < _capw[sp]: Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1", '        for sp, cost in _order:\n            k = min(slots, max(0, _capw[sp] - own[sp]))', '            _order = sorted(_order, key=lambda sc: (own[sc[0]] / max(1.0, float(_capw[sc[0]])) if _capw[sc[0]] > 0 else 9.0))']
for a_, b_ in zip(OLD25, NEW25):
    assert s.count(a_) == 1, ('ANCHOR25', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'herd_shop_mode': 0, 'herd_shop_base': 4, 'herd_shop_base_sheep': 2, 'herd_shop_k': 2.0})
# ===== 瓜: 收割日先浇再收(fix_reps26) =====
OLD26 = ["                    if not t.get('watered_today', False) and not (crop == 'MELON' and age >= _P['melon_harvest_age']) and not (crop == 'WHEAT' and age >= 5):", "                    elif crop == 'MELON' and age >= _P['melon_harvest_age']:\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)", "                        if age >= _P['melon_harvest_age']: crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):"]
NEW26 = ["                    if not t.get('watered_today', False) and not (crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and not _P['melon_water_first']) or yu >= 6)) and not (crop == 'WHEAT' and age >= 5):", "                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):\n                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)", "                        if age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or t.get('yield_units', 0) >= 6)): crops_harvest.append((x, y))\n                        elif not t.get('watered_today', False):"]
for a_, b_ in zip(OLD26, NEW26):
    assert s.count(a_) == 1, ('ANCHOR26', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'melon_water_first': 0})
# ===== 看对手: 畜群扣对手供给 / 鹅补空车道 / 莓让路(fix_reps27) =====
OLD27 = ["        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))", "    straw_have = n_straw + seeds.get('STRAWBERRY', 0)", "        tgt = _P['straw_s0'] + (_P['straw_cap'] - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))"]
NEW27 = ["        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))\n        # 看对手(USER 0903: 这是双方博弈): 对手农场可见 —— 它的牛羊在同一市场供奶毛, 扣掉 opp_herd_k × 对手数; 对手无鹅而城里有蛋店 → 上鹅(蛋 $50 硬地板)\n        if _P['opp_herd_k'] > 0:\n            _capw['COW'] = max(int(_P['opp_herd_floor']), int(round(_capw['COW'] - _P['opp_herd_k'] * opp_cnt['COW'])))\n            _capw['SHEEP'] = max(int(_P['opp_herd_floor']), int(round(_capw['SHEEP'] - _P['opp_herd_k'] * opp_cnt['SHEEP'])))\n        if _P['goose_shop_mode']:\n            _capw['GOOSE'] = max(_capw['GOOSE'], int(_P['goose_base'] + 2 * _n_egg - _P['opp_herd_k'] * opp_cnt['GOOSE']))", "    straw_have = n_straw + seeds.get('STRAWBERRY', 0)\n    _opp_straw = 0\n    if len(obs['farms']) > 1:\n        for row in obs['farms'][1 - p]['tiles']:\n            for t in row:\n                if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': _opp_straw += 1\n    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))", "        tgt = _P['straw_s0'] + (_straw_cap_eff - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))"]
for a_, b_ in zip(OLD27, NEW27):
    assert s.count(a_) == 1, ('ANCHOR27', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'opp_herd_k': 0.0, 'opp_herd_floor': 3, 'goose_shop_mode': 0, 'goose_base': 1, 'opp_straw_k': 0.0, 'opp_straw_ref': 30, 'straw_cap_floor': 20})
# ===== 需求式畜群上限(fix_reps28) =====
OLD28 = "        if _P['opp_herd_k'] > 0:"
NEW28 = "        if _P['herd_shop_mode'] == 2:\n            # 需求式(USER 0903: 价格是动态的): 城镇日消费 D = 1 + 6×店(单品店 12) [引擎]; 供给 = 我方 + 对手日产; 上限 = D×松弛/单畜日产 − opp_k×对手数\n            _D = {'MILK': 1 + 6 * _n_milk, 'WOOL': 1 + 12 * _n_yarn, 'EGG': 1 + 6 * _n_egg}\n            _yd = {'COW': 1.5, 'SHEEP': 4.0 / 3, 'GOOSE': 2.0}\n            _capw['COW'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_cow']), int(_D['MILK'] * _P['herd_slack'] / _yd['COW'] - _P['opp_herd_k'] * opp_cnt['COW'])))\n            _capw['SHEEP'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_sheep']), int(_D['WOOL'] * _P['herd_slack'] / _yd['SHEEP'] - _P['opp_herd_k'] * opp_cnt['SHEEP'])))\n        elif _P['opp_herd_k'] > 0:"
assert s.count(OLD28) == 1, ('ANCHOR28', s.count(OLD28))
s = s.replace(OLD28, NEW28)
P.update({'herd_slack': 1.5})
# ===== 动态价格: 预测价估值 + 涨价前持有(fix_reps29) =====
OLD29 = ['    def px(it, d):\n        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35', "        if _sell_now:\n            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)"]
NEW29 = ["    # 动态博弈(USER 0903): 价格不是常数. 供给 = 我方 + 对手(农场可见)日产, 需求 = 城镇日耗(中心 1 + 每店 6, 单品店 12); 预测库存 = 现库存 + (供−需)×px_horizon; 预测价 = 引擎价格函数在预测库存上的值\n    _shops_f = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n    _cnt = lambda names: sum(1 for s_ in _shops_f if s_ in names)\n    _DEM = {'MILK': 1 + 6 * _cnt(('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')), 'WOOL': 1 + 12 * _cnt(('YARN_STORE',)), 'EGG': 1 + 6 * _cnt(('BAKERY', 'BRUNCH_SPOT')),\n            'STRAWBERRY': 1 + 6 * _cnt(('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')), 'WHEAT': 1 + 6 * _cnt(('BAKERY', 'PIZZA_SHOP', 'ICE_CREAM_SHOP', 'FARMERS_MARKET')), 'MELON': 1 + 6 * _cnt(('FARMERS_MARKET', 'SMOOTHIE_SHOP')), 'FERTILIZER': 1 + 12 * _cnt(('PET_CAFE',))}\n    def _daily_supply(farm_tiles):\n        c = {'MILK': 0.0, 'WOOL': 0.0, 'EGG': 0.0, 'STRAWBERRY': 0.0, 'WHEAT': 0.0, 'MELON': 0.0, 'FERTILIZER': 0.0}\n        for row in farm_tiles:\n            for t in row:\n                if not isinstance(t, dict): continue\n                an = t.get('animal')\n                if an == 'COW': c['MILK'] += 1.5; c['FERTILIZER'] += 1\n                elif an == 'SHEEP': c['WOOL'] += 4.0 / 3; c['FERTILIZER'] += 1\n                elif an == 'GOOSE': c['EGG'] += 2.0; c['FERTILIZER'] += 1\n                elif t.get('kind') == 'PLANT':\n                    cr = t.get('crop')\n                    if cr == 'STRAWBERRY': c['STRAWBERRY'] += 0.8\n                    elif cr == 'WHEAT': c['WHEAT'] += 1.0\n                    elif cr == 'MELON': c['MELON'] += 0.5\n        return c\n    _SUP = _daily_supply(tiles)\n    if len(obs['farms']) > 1:\n        _SO = _daily_supply(obs['farms'][1 - p]['tiles'])\n        for k_ in _SUP: _SUP[k_] += _SO.get(k_, 0.0)\n    def px_forecast(it, d):\n        inv_now = float(mkinv.get(it, 10000)); flow = _SUP.get(it, 0.0) - _DEM.get(it, 1)\n        inv_f = max(0.0, inv_now + flow * _P['px_horizon'])\n        return float(_price(it, int(inv_f)))\n    def px(it, d):\n        if _P['px_forecast']: return max(1.0, px_forecast(it, d))\n        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35", "        def _hold(it):\n            if not _P['sell_hold_mode'] or hour >= 20 or day >= 28: return False\n            if sum(shed.values()) >= _P['sell_hold_cap']: return False\n            _shops_h = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n            _dem = {'STRAWBERRY': ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'), 'MILK': ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP'), 'WOOL': ('YARN_STORE',), 'EGG': ('BAKERY', 'BRUNCH_SPOT'), 'MELON': ('FARMERS_MARKET', 'SMOOTHIE_SHOP')}\n            D_ = 1 + (12 if it == 'WOOL' else 6) * sum(1 for s_ in _shops_h if s_ in _dem.get(it, ()))\n            inv_now = float(mkinv.get(it, 10000)); now_px = float(mkpx.get(it, 0))\n            # 无对手日产信息时用市场库存趋势: 昨日同小时价 vs 现价 (hh 历史)\n            hh = (_PX.get('hh') or {}).get(it) or []\n            fut = float(_price(it, int(max(0.0, inv_now - D_ * _P['px_horizon']))))   # 若无人再卖, 城镇消耗 D_×horizon 后的价\n            return now_px < fut * _P['sell_hold_ratio']\n        if _sell_now:\n            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):\n                if not _hold(it): sell_all(it)"]
for a_, b_ in zip(OLD29, NEW29):
    assert s.count(a_) == 1, ('ANCHOR29', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'px_forecast': 0, 'px_horizon': 1.0, 'sell_hold_mode': 0, 'sell_hold_ratio': 0.8, 'sell_hold_cap': 60})
# ===== h0 雇工优先 + 便宜肥买入(fix_reps30, 自审) =====
OLD30 = ['    if day == 0 and hour == 0:\n        market = (buys + hire_o)[:10]\n    else:\n        market = (sells + feed_o + hire_o + rest_o)[:10]', '    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)']
NEW30 = ["    if day == 0 and hour == 0:\n        market = (buys + hire_o)[:10]\n    elif _P['hire_first_h0'] and hour == 0 and hire_o and money >= sum(float(fib[min(k, 19)]) for k in range(hired, hired + len(hire_o))) + reserve:\n        market = (hire_o + sells + feed_o + rest_o)[:10]   # 雇工先于卖单: h0 现金本就够付工钱时, 不让卖单挤掉雇工(自审: 78 次/局落到 h1)\n    else:\n        market = (sells + feed_o + hire_o + rest_o)[:10]", "    if _P['fert_buy_mode'] and float(mkpx.get('FERTILIZER', 100)) < _P['fert_buy_px'] and 8 <= day <= 25:\n        _need_f = len(crops_fert) + _tmrw_fert - shed.get('FERTILIZER', 0) - sum(iv.get('FERTILIZER', 0) for iv in invs)\n        if _need_f > 0: Q.append((['BUY_PRODUCT', 'FERTILIZER', int(_need_f)], float(mkpx.get('FERTILIZER', 100)) * 1.1 + 1.0))\n    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)"]
for a_, b_ in zip(OLD30, NEW30):
    assert s.count(a_) == 1, ('ANCHOR30', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'hire_first_h0': 0, 'fert_buy_mode': 0, 'fert_buy_px': 40.0})
# ===== 同格先做完(fix_reps31, kenjo 磁带 FE CA CO 链) =====
OLD31 = '    free_units = set(range(n_units))\n    for _round in range(n_units):'
NEW31 = "    free_units = set(range(n_units))\n    if _P['fert_chain']:\n        for ui in range(n_units):\n            if ops[ui] is not None or inv_of[ui].get('FERTILIZER', 0) <= 0: continue\n            u = units[ui]; t_ = tiles[u[1]][u[0]] if 0 <= u[1] < 10 and 0 <= u[0] < 10 else None\n            if isinstance(t_, dict) and t_.get('kind') == 'PLANT' and t_.get('crop') == 'STRAWBERRY' and t_.get('fertilized_until_day', -1) < day and ((day - t_.get('planted_day', day)) in (9, 11, 13, 15) or (_P['fert_chain'] >= 2 and (day - t_.get('planted_day', day)) in (8, 10, 12, 14))):\n                ti_ = next((i_ for i_, x_ in enumerate(tasks) if x_.get('tile') == u and x_['kind'] == 'FERTILIZE' and not x_.get('taken')), None)\n                if ti_ is not None: tasks[ti_]['taken'] = True\n                ops[ui] = ['FERTILIZE']; claimed.add(u); free_units.discard(ui); _LAST[ui] = ('FERT_CHAIN', u)\n    if _P['end_drop_mode'] == 2 and day >= 29:\n        for ui in range(n_units):\n            if ops[ui] is not None: continue\n            u = units[ui]; sh = shed_near(u); ds = dist(u, sh); cv, n_car = carried_value(inv_of[ui])\n            if cv > 0 and hour + ds + 1 >= int(_P['end_drop_dl']) - _P['drop_eve_margin']:\n                m_ = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m_] if m_ else ['DROP']; free_units.discard(ui); _LAST[ui] = ('END_DROP', sh)\n    if _P['chain_first']:\n        _pri = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}\n        for ui in range(n_units):\n            u = units[ui]; here = [(_pri.get(x['kind'], 9), ti) for ti, x in enumerate(tasks) if not x.get('taken') and x.get('tile') == u and x['kind'] in _pri and x['val'] > 0\n                    and not (x['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]\n            if here:\n                here.sort(); ti = here[0][1]; x = tasks[ti]; x['taken'] = True; claimed.add(u)\n                ops[ui] = x['act']; _LAST[ui] = (x['kind'], u); free_units.discard(ui)\n    for _round in range(n_units):"
assert s.count(OLD31) == 1, ('ANCHOR31', s.count(OLD31))
s = s.replace(OLD31, NEW31)
P.update({'chain_first': 0})
# ===== v48 式卖量滚动搜索(fix_reps32) =====
OLD32 = "        if _sell_now:\n            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):\n                if not _hold(it): sell_all(it)"
NEW32 = "        def _rollout_qty(it, have):\n            # 返回该小时该品应卖件数(v48 v23.simulator 机制): 逐件锁步收入 + 折扣×剩余×滚动后价\n            if have <= 0: return 0\n            if sum(shed.values()) >= _P['sell_hold_cap'] or hour >= 20 or day >= 28: return have\n            _shops_r = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n            _SP = {'BAKERY': ('WHEAT', 'EGG'), 'BRUNCH_SPOT': ('EGG', 'STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT', 'STRAWBERRY', 'MELON'), 'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('FERTILIZER',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'), 'YARN_STORE': ('WOOL',)}\n            tick = sum((2 if len(_SP.get(sh_, ())) == 1 else 1) for sh_ in _shops_r if it in _SP.get(sh_, ()))\n            inv0 = int(mkinv.get(it, 10000))\n            try: sup_turn = float(_SUP_EARLY.get(it, 0.0)) / 24.0\n            except Exception: sup_turn = 0.0\n            step0 = day * 24 + hour; H = int(_P['sell_roll_h'])\n            best_q, best_obj = have, -1e18\n            for q in sorted({0, have, have // 4, have // 2, (3 * have) // 4}):\n                inv = inv0; rev = 0.0\n                for _ in range(q):\n                    pq = _price(it, inv); rev += pq\n                    if pq > 1: inv += 1\n                for off in range(H):\n                    fs = step0 + off; inv += int(round(sup_turn))\n                    if fs % 4 == 0: inv -= tick\n                    if fs % 24 == 0: inv -= 1\n                obj = rev + _P['sell_roll_disc'] * (have - q) * _price(it, max(0, inv))\n                if obj > best_obj + 1e-9: best_obj, best_q = obj, q\n            return best_q\n        if _sell_now:\n            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):\n                if _P['sell_roll_mode']:\n                    q_ = _rollout_qty(it, shed.get(it, 0))\n                    if q_ > 0: sell_all(it, shed.get(it, 0) - q_)\n                elif not _hold(it): sell_all(it)"
assert s.count(OLD32) == 1, ('ANCHOR32', s.count(OLD32))
s = s.replace(OLD32, NEW32)
P.update({'sell_roll_mode': 0, 'sell_roll_h': 24, 'sell_roll_disc': 0.95})
# ===== 写死常数 → 旋钮(fix_reps33, USER: 参数有遗漏导致搜索不全面) =====
REPS33 = [
    ("'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= 13 else 0,", "'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _P['plant_last_straw'] else 0,"),
    ("'PLANT_MELON': seeds.get('MELON', 0) if day <= 17 else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= 24 else 0}", "'PLANT_MELON': seeds.get('MELON', 0) if day <= _P['plant_last_melon'] else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0}"),
    ("    if 1 <= day <= 27 and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:", "    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:"),
    ('    want = int(max(min(top, need), 3 if day < 10 else 4))', "    want = int(max(min(top, need), _P['hands_min_early'] if day < 10 else _P['hands_min_late']))"),
    ('    reserve = (20 if hour >= 18 else 0) + 30                                   # 明日首 6 工 $20 + 零头', "    reserve = (_P['reserve_eve'] if hour >= 18 else 0) + _P['reserve_base']   # 明日首 6 工 $20 + 零头(可搜)"),
    ("        if sw > 0 and hour in (6, 18): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)", "        if sw > 0 and hour % int(_P['wheat_sell_every']) == 6 % int(_P['wheat_sell_every']): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)"),
    ("    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * 1.1 + 1.0", "    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * _P['buy_px_mult'] + 1.0"),
]
for a_, b_ in REPS33:
    assert s.count(a_) == 1, ('ANCHOR33', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'plant_last_straw': 13, 'plant_last_melon': 17, 'plant_last_wheat': 24, 'wheat_buy_last': 27, 'hands_min_early': 3, 'hands_min_late': 4, 'reserve_eve': 20, 'reserve_base': 30, 'wheat_sell_every': 12, 'buy_px_mult': 1.1})
# ===== 采购顺序权重 / 囤口粮 / 晚期雇工(fix_reps34, SEARCH_SPACE §六 A 类) =====
OLD34 = ['    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)', "    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0       # 口粮留仓: 穷时 1 天, 富时 feed_buf_k 天(F1 磁带: d6-8 麦 12-13, 瓜钱到账后 40-55)", "    top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else _P['hands_late'])"]
NEW34 = ["    # 4a. 采购顺序权重(可搜; 默认复现原顺序): 饲料缺口/地/畜/莓/瓜/麦/明日口粮\n    def _cat_w(o):\n        k = o[0]\n        if k == 'BUY_PRODUCT' and o[1] == 'WHEAT': return _P['bo_feed'] if o is _feed_first else _P['bo_feed_tmrw']\n        if k == 'BUY_PRODUCT': return _P['bo_fert']\n        if k == 'BUY_LAND': return _P['bo_land']\n        if k == 'BUY_ANIMAL': return _P['bo_herd']\n        if k == 'BUY_SEED': return {'STRAWBERRY': _P['bo_straw'], 'MELON': _P['bo_melon'], 'WHEAT': _P['bo_wheat']}.get(o[1], 5.0)\n        return 9.0\n    _feed_first = Q[0][0] if (Q and feed_today > 0) else None\n    if _P['bo_mode']: Q.sort(key=lambda oc: _cat_w(oc[0]))\n    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)", "    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0       # 口粮留仓: 穷时 1 天, 富时 feed_buf_k 天(F1 磁带: d6-8 麦 12-13, 瓜钱到账后 40-55)\n    if _P['wheat_bulk_days'] > 0 and money >= _P['rich_cash'] and float(mkpx.get('WHEAT', 25)) < _P['wheat_bulk_px']: _bufk = max(_bufk, float(_P['wheat_bulk_days']))   # 便宜时囤口粮", "    top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else (_P['hands_late2'] if day >= _P['hands_late_from'] else _P['hands_late']))"]
for a_, b_ in zip(OLD34, NEW34):
    assert s.count(a_) == 1, ('ANCHOR34', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'bo_mode': 0, 'bo_feed': 0.0, 'bo_land': 1.0, 'bo_herd': 2.0, 'bo_straw': 3.0, 'bo_melon': 4.0, 'bo_wheat': 5.0, 'bo_feed_tmrw': 6.0, 'bo_fert': 5.5, 'wheat_bulk_days': 0, 'wheat_bulk_px': 30.0, 'hands_late_from': 99, 'hands_late2': 10})
# ===== h0 卖单上限 + 喂食净需求模式 2(fix_reps35, 本地小修) =====
OLD35 = ['    sells.sort(key=lambda o: -o[2])', "        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0; _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)   # 天梯回放: 收麦单位手上 20-50 麦, 喂食单位取不到 ⇒ 未喂 9-10/夜"]
NEW35 = ["    sells.sort(key=lambda o: -o[2])\n    if hour == 0 and len(sells) > int(_P['h0_sell_max']): sells = sells[:int(_P['h0_sell_max'])]   # h0 给雇工腾位(自审: 78 次/局雇工落 h1)", "        if _P['feed_net_carried'] == 2:\n            _unfed_tiles = [(a_[0], a_[1]) for a_ in animals if not a_[3]]\n            _carried_wheat = sum(inv_of[i_].get('WHEAT', 0) for i_ in range(n_units) if any(abs(units[i_][0] - tx) + abs(units[i_][1] - ty) <= 2 for tx, ty in _unfed_tiles))   # 只算离未喂动物 2 格内单位的麦(物流计数: 站畜栏无麦 1405/2 局而仓有麦)\n        else:\n            _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0\n        _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)"]
for a_, b_ in zip(OLD35, NEW35):
    assert s.count(a_) == 1, ('ANCHOR35', s.count(a_), a_[:80])
    s = s.replace(a_, b_)
P.update({'h0_sell_max': 99})
# ===== 例程调度器(fix_reps36, 碰核心) =====
OLD36 = "    free_units = set(range(n_units))\n    if _P['fert_chain']:\n        for ui in range(n_units):\n            if ops[ui] is not None or inv_of[ui].get('FERTILIZER', 0) <= 0: continue\n            u = units[ui]; t_ = tiles[u[1]][u[0]] if 0 <= u[1] < 10 and 0 <= u[0] < 10 else None\n            if isinstance(t_, dict) and t_.get('kind') == 'PLANT' and t_.get('crop') == 'STRAWBERRY' and t_.get('fertilized_until_day', -1) < day and ((day - t_.get('planted_day', day)) in (9, 11, 13, 15) or (_P['fert_chain'] >= 2 and (day - t_.get('planted_day', day)) in (8, 10, 12, 14))):\n                ti_ = next((i_ for i_, x_ in enumerate(tasks) if x_.get('tile') == u and x_['kind'] == 'FERTILIZE' and not x_.get('taken')), None)\n                if ti_ is not None: tasks[ti_]['taken'] = True\n                ops[ui] = ['FERTILIZE']; claimed.add(u); free_units.discard(ui); _LAST[ui] = ('FERT_CHAIN', u)\n    if _P['end_drop_mode'] == 2 and day >= 29:"
NEW36 = "    free_units = set(range(n_units))\n    if _P['routine_mode']:\n        # ---- 例程调度器(0903 核心测试): 静态分组 + 固定顺序 ----\n        _by_tile = {}\n        for ti, x in enumerate(tasks):\n            if x.get('taken') or x.get('tile') is None: continue\n            _by_tile.setdefault(x['tile'], []).append(ti)\n        _pri_r = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}\n        _tiles_all = sorted(_by_tile.keys(), key=lambda c: (c[0], c[1]))\n        _anim_tiles = [c for c in _tiles_all if any(tasks[ti]['kind'] in ('FEED', 'CARE', 'COLLECT_FERTILIZER') for ti in _by_tile[c])]\n        _crop_tiles = [c for c in _tiles_all if c not in set(_anim_tiles)]\n        # 空格(可种)也按行序分给单位\n        _plant_free = sorted([c for c in crop_free if c not in claimed], key=lambda c: (c[0], c[1]))\n        _groups = [[] for _ in range(n_units)]\n        for i_, c in enumerate(_anim_tiles): _groups[i_ % n_units].append(c)\n        if n_units > 0:\n            _per = max(1, -(-len(_crop_tiles) // n_units))\n            for i_ in range(n_units): _groups[i_] += _crop_tiles[i_ * _per:(i_ + 1) * _per]\n            _perf = max(1, -(-len(_plant_free) // n_units))\n            _pfree = {i_: _plant_free[i_ * _perf:(i_ + 1) * _perf] for i_ in range(n_units)}\n        else: _pfree = {}\n        def _step_to(u, tgt):\n            m_ = _mv(u[0], u[1], tgt[0], tgt[1]); return [m_] if m_ else None\n        _near_shed_unit = min(range(n_units), key=lambda i_: dist(units[i_], shed_near(units[i_]))) if n_units else -1\n        for ui in range(n_units):\n            if ops[ui] is not None: continue\n            u = units[ui]; inv_ = inv_of[ui]; grp = _groups[ui] if ui < len(_groups) else []\n            sh = shed_near(u); ds = dist(u, sh)\n            unfed_g = [c for c in grp if any(tasks[ti]['kind'] == 'FEED' for ti in _by_tile.get(c, []))]\n            fert_g = [c for c in grp if any(tasks[ti]['kind'] == 'FERTILIZE' for ti in _by_tile.get(c, []))]\n            act = None\n            # ⓪ 放畜 / 取畜 / 建棚(离仓最近的单位负责; 背着动物的先去放)\n            _carry_an = next((sp_ for sp_ in ('COW', 'SHEEP', 'GOOSE') if inv_.get(sp_, 0) > 0), None)\n            if _carry_an is not None:\n                _emp = coops_empty if _carry_an == 'GOOSE' else pastures_empty\n                _targs = [c for c in _emp if c not in claimed]\n                if _targs:\n                    tt = min(_targs, key=lambda c: dist(u, c))\n                    if u == tt: claimed.add(tt); act = ['PLACE', _carry_an]\n                    else: act = _step_to(u, tt)\n            if act is None and ui == _near_shed_unit:\n                _bt = [ti for ti, x in enumerate(tasks) if not x.get('taken') and x['kind'] == 'BUILD']\n                if _bt:\n                    x = tasks[_bt[0]]; cands_ = [c for c in free_slots[x['pool']] if c not in claimed]\n                    if cands_:\n                        tt = cands_[0]\n                        if u == tt: x['taken'] = True; claimed.add(tt); act = x['act']\n                        else: act = _step_to(u, tt)\n                if act is None and not any(inv_.get(sp_, 0) for sp_ in ('COW', 'SHEEP', 'GOOSE')):\n                    if pools['ANIMAL_P'] > 0 and [c for c in pastures_empty if c not in claimed]:\n                        if ds == 0: sp_ = 'COW' if shed_left.get('COW', 0) > 0 else 'SHEEP'; shed_left[sp_] = shed_left.get(sp_, 0) - 1; pools['ANIMAL_P'] -= 1; act = ['PICKUP', sp_, 1]\n                        else: act = _step_to(u, sh)\n                    elif pools['ANIMAL_C'] > 0 and [c for c in coops_empty if c not in claimed]:\n                        if ds == 0: shed_left['GOOSE'] = shed_left.get('GOOSE', 0) - 1; pools['ANIMAL_C'] -= 1; act = ['PICKUP', 'GOOSE', 1]\n                        else: act = _step_to(u, sh)\n            # ① 取麦 / 取肥\n            if act is None and unfed_g and inv_.get('WHEAT', 0) <= 0 and pools['WHEAT'] > 0:\n                if ds == 0: k_ = min(int(_V['wheat_k']), len(unfed_g), pools['WHEAT']); pools['WHEAT'] -= k_; act = ['PICKUP', 'WHEAT', k_]\n                else: act = _step_to(u, sh)\n            elif fert_g and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and not unfed_g:\n                if ds == 0: k_ = min(int(_V['fert_take']), len(fert_g), pools['FERT']); pools['FERT'] -= k_; act = ['PICKUP', 'FERTILIZER', k_]\n                else: act = _step_to(u, sh)\n            if act is None:\n                # ② 动物 → ③ 作物: 先看当前格能做的, 再按固定顺序找下一个目标\n                order_tiles = [c for c in grp if c in _anim_tiles] + [c for c in grp if c not in _anim_tiles]\n                target = None; tgt_ti = None\n                for c in order_tiles:\n                    cand = [ti for ti in _by_tile.get(c, []) if not tasks[ti].get('taken') and tasks[ti]['kind'] in _pri_r\n                            and not (tasks[ti]['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0) and not (tasks[ti]['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]\n                    if cand:\n                        cand.sort(key=lambda ti: _pri_r[tasks[ti]['kind']]); target = c; tgt_ti = cand[0]; break\n                if target is None:\n                    # 种植: 组内空格 + 有种子\n                    for crop_, base_ in (('STRAWBERRY', 0), ('MELON', 0), ('WHEAT', 0)):\n                        if hour <= 20 and pools.get('PLANT_' + crop_, 0) > 0:\n                            cf = [c for c in _pfree.get(ui, []) if c not in claimed]\n                            if cf: target = min(cf, key=lambda c: dist(u, c)); tgt_ti = ('plant', crop_); break\n                if target is not None:\n                    if u == target:\n                        if isinstance(tgt_ti, tuple):\n                            claimed.add(target); pools['PLANT_' + tgt_ti[1]] -= 1; act = ['PLANT', tgt_ti[1]]\n                        else:\n                            x = tasks[tgt_ti]; x['taken'] = True; claimed.add(target); act = x['act']; _LAST[ui] = (x['kind'], target)\n                    else:\n                        act = _step_to(u, target)\n            if act is None:\n                # ④ 送货 / ⑤ 空转\n                carried = sum(v for k_, v in inv_.items() if k_ not in ('COW', 'SHEEP', 'GOOSE'))\n                if carried > 0 and (hour >= 20 or carried >= int(_P['drop_full_n'])):\n                    act = ['DROP'] if ds == 0 else _step_to(u, sh)\n                if act is None: act = ['PASS']\n            ops[ui] = act; free_units.discard(ui)\n    if _P['fert_chain']:\n        for ui in range(n_units):\n            if ops[ui] is not None or inv_of[ui].get('FERTILIZER', 0) <= 0: continue\n            u = units[ui]; t_ = tiles[u[1]][u[0]] if 0 <= u[1] < 10 and 0 <= u[0] < 10 else None\n            if isinstance(t_, dict) and t_.get('kind') == 'PLANT' and t_.get('crop') == 'STRAWBERRY' and t_.get('fertilized_until_day', -1) < day and ((day - t_.get('planted_day', day)) in (9, 11, 13, 15) or (_P['fert_chain'] >= 2 and (day - t_.get('planted_day', day)) in (8, 10, 12, 14))):\n                ti_ = next((i_ for i_, x_ in enumerate(tasks) if x_.get('tile') == u and x_['kind'] == 'FERTILIZE' and not x_.get('taken')), None)\n                if ti_ is not None: tasks[ti_]['taken'] = True\n                ops[ui] = ['FERTILIZE']; claimed.add(u); free_units.discard(ui); _LAST[ui] = ('FERT_CHAIN', u)\n    if _P['end_drop_mode'] == 2 and day >= 29:"
assert s.count(OLD36) == 1, ('ANCHOR36', s.count(OLD36))
s = s.replace(OLD36, NEW36)
P.update({'routine_mode': 0})
# ===== REPS37: 晚期麦引擎(0903 天梯时段切分: d27-29 对手 25 麦格 vs 我 2) =====
P.update({'wheat_cap_late': P.get('wheat_cap', 26), 'wheat_late_from': 99})
# ===== REPS38: herd_shift(0903 时段切分: d9-14 kenjo 牛奶/羊毛领先 = 畜群更早) =====
P.update({'herd_shift': 0})
# ===== REPS39: 终局放回截止(0903 实测: vN12p 终局手上残留麦 24-34 单位 + 蛋/莓, kenjo 0) =====
P.update({'end_drop_dl': 23})
# ===== REPS40: 终局按距离回仓 =====
P.update({'end_drop_mode': 0})
# ===== REPS42: fert_keep_last =====
P.update({'fert_keep_last': 26})
# ===== REPS43: fert_chain =====
P.update({'fert_chain': 0})
# ===== REPS44: route_mode 路线队列(对源文本替换) =====
OLD44A = '_LAST = {}'
NEW44A = '_LAST = {}\n_ROUTE = {}'
assert s.count(OLD44A) == 1, ('ANCHOR44A', s.count(OLD44A))
s = s.replace(OLD44A, NEW44A)
OLD44B = "            ops[ui] = [m] if m else x['act']\n            _LAST[ui] = (x['kind'], tile)"
NEW44B = "            ops[ui] = [m] if m else x['act']\n            _LAST[ui] = (x['kind'], tile)\n            if _P['route_mode']:\n                _cands = [(ti2, x2) for ti2, x2 in enumerate(tasks) if not x2.get('taken') and x2.get('tile') is not None and x2['val'] >= _P['route_minval'] and x2['tile'] != tile and dist(x2['tile'], tile) <= int(_P['route_r'])\n                          and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]\n                _q = [(x['kind'], tile)] if m else []; _cur = tile\n                while _cands and len(_q) < int(_P['route_n']):\n                    _j = min(range(len(_cands)), key=lambda i2: (dist(_cands[i2][1]['tile'], _cur), -_cands[i2][1]['val'])); ti2, x2 = _cands.pop(_j); _q.append((x2['kind'], x2['tile'])); _cur = x2['tile']\n                _ROUTE[ui] = _q"
assert s.count(OLD44B) == 1, ('ANCHOR44B', s.count(OLD44B))
s = s.replace(OLD44B, NEW44B)
OLD44C = '    for _round in range(n_units):\n        best = None'
NEW44C = "    if _P['route_mode']:\n        for ui in range(n_units):\n            if ops[ui] is not None or not _ROUTE.get(ui): continue\n            u = units[ui]; q = _ROUTE[ui]\n            while q:\n                kd, tl = q[0]\n                ti2 = next((i2 for i2, x2 in enumerate(tasks) if x2['kind'] == kd and x2.get('tile') == tl and not x2.get('taken') and x2['val'] > 0\n                            and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)), None)\n                if ti2 is None or dist(u, tl) > int(_P['route_r']) + 2: q.pop(0); continue\n                x2 = tasks[ti2]; x2['taken'] = True; claimed.add(tl); m2 = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m2] if m2 else x2['act']; _LAST[ui] = (x2['kind'], tl); free_units.discard(ui)\n                if not m2: q.pop(0)\n                break\n    for _round in range(n_units):\n        best = None"
assert s.count(OLD44C) == 1, ('ANCHOR44C', s.count(OLD44C))
s = s.replace(OLD44C, NEW44C)
P.update({'route_mode': 0, 'route_r': 2, 'route_n': 3, 'route_minval': 30.0})
# ===== REPS45: adj_k 邻格加权(对源文本替换) =====
OLD45 = "            opts.append(((x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"
NEW45 = "            opts.append(((x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * (_P['adj_k'] if d == 1 else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"
assert s.count(OLD45) == 1, ('ANCHOR45', s.count(OLD45))
s = s.replace(OLD45, NEW45)
P.update({'adj_k': 1.0})
# ===== REPS46: zone_mode 分区作物承包(对源文本替换) =====
OLD46A = '_ROUTE = {}'
NEW46A = '_ROUTE = {}\n_ZONES = {}'
assert s.count(OLD46A) == 1, ('ANCHOR46A', s.count(OLD46A))
s = s.replace(OLD46A, NEW46A)
OLD46C = "    if _P['route_mode']:\n        for ui in range(n_units):\n            if ops[ui] is not None or not _ROUTE.get(ui): continue"
NEW46C = "    if _P['zone_mode'] and n_units >= 3:\n        _ck = ('WATER', 'HARVEST', 'FERTILIZE')\n        if _ZONES.get('day') != day or hour == 0:\n            _ct = sorted({x['tile'] for x in tasks if x.get('tile') is not None and x['kind'] in _ck}, key=lambda c: (c[1] // 2, c[0] if (c[1] // 2) % 2 == 0 else -c[0]))\n            _nz = max(0, min(n_units - int(_P['zone_keep']), -(-len(_ct) // int(_P['zone_size']))))\n            _per = -(-len(_ct) // _nz) if _nz else 0\n            _ZONES.clear(); _ZONES['day'] = day; _ZONES['zones'] = [set(_ct[i_ * _per:(i_ + 1) * _per]) for i_ in range(_nz)]; _ZONES['units'] = list(range(n_units - _nz, n_units))\n        for zi_, ui in enumerate(_ZONES.get('units', [])):\n            if ui >= n_units or ops[ui] is not None or zi_ >= len(_ZONES['zones']): continue\n            z_ = _ZONES['zones'][zi_]; u = units[ui]; inv_ = inv_of[ui]\n            due_ = [x for x in tasks if not x.get('taken') and x['kind'] == 'FERTILIZE' and x['tile'] in z_ and x['val'] > 0]\n            if due_ and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and hour <= int(_P['zone_fert_h']):\n                sh = shed_near(u)\n                if dist(u, sh) == 0: k_ = min(len(due_), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[ui] = ['PICKUP', 'FERTILIZER', k_]\n                else: ops[ui] = [_mv(u[0], u[1], sh[0], sh[1])]\n                free_units.discard(ui); _LAST[ui] = ('ZONE_FERT', sh); continue\n            cand_ = [(ti_, x) for ti_, x in enumerate(tasks) if not x.get('taken') and x['kind'] in _ck and x['tile'] in z_ and x['val'] > 0 and not (x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]\n            if not cand_: continue\n            ti_, x = min(cand_, key=lambda p_: (dist(u, p_[1]['tile']), -p_[1]['val'])); tl = x['tile']\n            x['taken'] = True; claimed.add(tl); m_ = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m_] if m_ else x['act']; _LAST[ui] = (x['kind'], tl); free_units.discard(ui)\n    if _P['route_mode']:\n        for ui in range(n_units):\n            if ops[ui] is not None or not _ROUTE.get(ui): continue"
assert s.count(OLD46C) == 1, ('ANCHOR46C', s.count(OLD46C))
s = s.replace(OLD46C, NEW46C)
P.update({'zone_mode': 0, 'zone_keep': 2, 'zone_size': 20, 'zone_fert_h': 18})
# ===== REPS47: straw_fert_val_k 全模式生效(对源文本替换) =====
OLD47 = "                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * (_P['straw_fert_val_k'] if _sfm == 2 else 1.0)) - p_fert, need='FERT')"
NEW47 = "                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * _P['straw_fert_val_k']) - p_fert, need='FERT')"
assert s.count(OLD47) == 1, ('ANCHOR47', s.count(OLD47))
s = s.replace(OLD47, NEW47)
# ===== REPS48: water_anticipate(对源文本替换) =====
OLD48 = "                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1"
NEW48 = "                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and (fu >= day or (_P['water_anticipate'] and (t.get('fertilized_until_day', -1) < day) and ((9 <= age <= 10 or 13 <= age <= 14) if _P['straw_fert_mode'] == 1 else 8 <= age <= 15) and (shed.get('FERTILIZER', 0) + sum(iv.get('FERTILIZER', 0) for iv in invs)) > 0))) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1; water_anticipate: 今日待施肥且有肥 ⇒ 视同已施"
assert s.count(OLD48) == 1, ('ANCHOR48', s.count(OLD48))
s = s.replace(OLD48, NEW48)
P.update({'water_anticipate': 0})
# ===== REPS49: berry_keeper(对源文本替换) =====
OLD49A = '_ZONES = {}'
NEW49A = '_ZONES = {}\n_KEEP = {}'
assert s.count(OLD49A) == 1, ('ANCHOR49A', s.count(OLD49A))
s = s.replace(OLD49A, NEW49A)
OLD49C = "    if _P['zone_mode'] and n_units >= 3:"
NEW49C = "    if _P['berry_keeper'] and n_units >= 2 and day >= 8:\n        _ku = int(_P['berry_keeper_unit'])\n        if _ku < n_units and ops[_ku] is None:\n            if _KEEP.get('day') != day: _KEEP.clear(); _KEEP['day'] = day; _KEEP['picked'] = 0\n            _due = []\n            for _y in range(10):\n                for _x in range(10):\n                    _t = tiles[_y][_x]\n                    if isinstance(_t, dict) and _t.get('kind') == 'PLANT' and _t.get('crop') == 'STRAWBERRY' and (day - _t.get('planted_day', day)) in (9, 11, 13, 15):\n                        _nf = _t.get('fertilized_until_day', -1) < day; _nw = not _t.get('watered_today', False)\n                        if (_nf or _nw) and (_x, _y) not in claimed: _due.append(((_x, _y), _nf, _nw))\n            if _due and hour <= int(_P['berry_keeper_h']):\n                u = units[_ku]; inv_ = inv_of[_ku]; _need_f = sum(1 for _c, _nf, _nw in _due if _nf)\n                sh = shed_near(u)\n                if _need_f > inv_.get('FERTILIZER', 0) and pools['FERT'] > 0 and not _KEEP['picked']:\n                    if dist(u, sh) == 0: k_ = min(_need_f - inv_.get('FERTILIZER', 0), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[_ku] = ['PICKUP', 'FERTILIZER', k_]; _KEEP['picked'] = 1\n                    else: ops[_ku] = [_mv(u[0], u[1], sh[0], sh[1])]\n                    free_units.discard(_ku); _LAST[_ku] = ('KEEP_FETCH', sh)\n                else:\n                    _cands = [(_c, _nf, _nw) for _c, _nf, _nw in _due if (_nf and inv_.get('FERTILIZER', 0) > 0) or _nw]\n                    if _cands:\n                        _c, _nf, _nw = min(_cands, key=lambda z: dist(u, z[0]))\n                        if u == _c:\n                            _act = ['FERTILIZE'] if (_nf and inv_.get('FERTILIZER', 0) > 0) else ['WATER']\n                            for x_ in tasks:\n                                if x_.get('tile') == _c and x_['kind'] == _act[0]: x_['taken'] = True\n                            ops[_ku] = _act; claimed.add(_c)\n                        else: ops[_ku] = [_mv(u[0], u[1], _c[0], _c[1])]\n                        free_units.discard(_ku); _LAST[_ku] = ('KEEP', _c)\n    if _P['zone_mode'] and n_units >= 3:"
assert s.count(OLD49C) == 1, ('ANCHOR49C', s.count(OLD49C))
s = s.replace(OLD49C, NEW49C)
P.update({'berry_keeper': 0, 'berry_keeper_unit': 0, 'berry_keeper_h': 20})
# ===== REPS50: straw_expire_k 到期莓必收(对源文本替换) =====
OLD50 = "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if (yu >= 4 or _cap_risk) else _P['harv_part_k']))"
NEW50 = "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (max(_P['harv_full_k'], _P['straw_expire_k']) if (yu >= 4 or _cap_risk or (_P['straw_expire_k'] > 0 and age >= 16)) else _P['harv_part_k']))"
assert s.count(OLD50) == 1, ('ANCHOR50', s.count(OLD50))
s = s.replace(OLD50, NEW50)
P.update({'straw_expire_k': 0.0})
# ===== REPS51: straw_demand_mode(对源文本替换) =====
OLD51 = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))"
NEW51 = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))\n    if _P['straw_demand_mode']:\n        _shp_s = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n        _Dst = 1 + 6 * sum(1 for s_ in _shp_s if s_ in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'))\n        _dcap = int(_Dst * _P['straw_demand_slack'] / _P['straw_yield_day'] - _P['straw_demand_oppk'] * _opp_straw)\n        _straw_cap_eff = max(int(_P['straw_cap_floor']), min(_straw_cap_eff, _dcap))"
assert s.count(OLD51) == 1, ('ANCHOR51', s.count(OLD51))
s = s.replace(OLD51, NEW51)
P.update({'straw_demand_mode': 0, 'straw_demand_slack': 2.0, 'straw_yield_day': 0.5, 'straw_demand_oppk': 1.0})
# ===== REPS52: 需求高城延长莓季(对源文本替换) =====
OLD52 = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))"
NEW52 = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))\n    _shp_hi = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n    _Dst_hi = 1 + 6 * sum(1 for s_ in _shp_hi if s_ in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'))\n    _pls_eff = int(_P['plant_last_straw_hi']) if _Dst_hi >= _P['straw_late_dem'] else int(_P['plant_last_straw'])\n    if _Dst_hi >= _P['straw_late_dem']: _straw_cap_eff = max(_straw_cap_eff, int(_P['straw_cap_hi']))"
assert s.count(OLD52) == 1, ('ANCHOR52', s.count(OLD52))
s = s.replace(OLD52, NEW52)
OLD52B = "             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _P['plant_last_straw'] else 0,"
NEW52B = "             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _pls_eff else 0,"
assert s.count(OLD52B) == 1, ('ANCHOR52B', s.count(OLD52B))
s = s.replace(OLD52B, NEW52B)
OLD52C = "    if _P['straw_start'] <= day <= _P['straw_end_day']:"
NEW52C = "    if _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):"
assert s.count(OLD52C) == 1, ('ANCHOR52C', s.count(OLD52C))
s = s.replace(OLD52C, NEW52C)
P.update({'straw_late_dem': 99, 'plant_last_straw_hi': 17, 'straw_cap_hi': 40})
# ===== REPS53: 第三波瓜(对源文本替换) =====
OLD53 = "    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:"
NEW53 = "    if _P['melon_wave3'] > 0 and day == _P['melon_wave3_day']:\n        k = min(int(_P['melon_wave3']), room)\n        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k\n    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:"
assert s.count(OLD53) == 1, ('ANCHOR53', s.count(OLD53))
s = s.replace(OLD53, NEW53)
OLD53B = "'PLANT_MELON': seeds.get('MELON', 0) if day <= _P['plant_last_melon'] else 0,"
NEW53B = "'PLANT_MELON': seeds.get('MELON', 0) if day <= max(_P['plant_last_melon'], _P['melon_wave3_day'] + 2) else 0,"
assert s.count(OLD53B) == 1, ('ANCHOR53B', s.count(OLD53B))
s = s.replace(OLD53B, NEW53B)
P.update({'melon_wave3': 0, 'melon_wave3_day': 13})
# ===== REPS54: 番茄模块(对源文本替换, 默认关) =====
OLD54_0 = "        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'FERTILIZER', 'WHEAT'): sell_all(it)"
NEW54_0 = "        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'TOMATO', 'CARROT', 'FERTILIZER', 'WHEAT'): sell_all(it)"
assert s.count(OLD54_0) == 1, ('ANCHOR54_0', s.count(OLD54_0))
s = s.replace(OLD54_0, NEW54_0)
OLD54_1 = "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):"
NEW54_1 = "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):"
assert s.count(OLD54_1) == 1, ('ANCHOR54_1', s.count(OLD54_1))
s = s.replace(OLD54_1, NEW54_1)
OLD54_2 = "    mel_have = n_melon + seeds.get('MELON', 0)"
NEW54_2 = "    if _P['tomato_mode'] and day == int(_P['tomato_day']):\n        _shp_t = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])\n        _nts = sum(1 for s_ in _shp_t if s_ in ('PIZZA_SHOP', 'FARMERS_MARKET'))\n        if _nts >= int(_P['tomato_shops_min']):\n            k = min(int(_P['tomato_n']), room)\n            if k > 0: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k\n    mel_have = n_melon + seeds.get('MELON', 0)"
assert s.count(OLD54_2) == 1, ('ANCHOR54_2', s.count(OLD54_2))
s = s.replace(OLD54_2, NEW54_2)
OLD54_3 = "    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25)"
NEW54_3 = "    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25); p_tomato = px('TOMATO', 60)"
assert s.count(OLD54_3) == 1, ('ANCHOR54_3', s.count(OLD54_3))
s = s.replace(OLD54_3, NEW54_3)
OLD54_4 = "                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat}.get(crop, 20)"
NEW54_4 = "                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat, 'TOMATO': p_tomato}.get(crop, 20)"
assert s.count(OLD54_4) == 1, ('ANCHOR54_4', s.count(OLD54_4))
s = s.replace(OLD54_4, NEW54_4)
OLD54_5 = "                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']"
NEW54_5 = "                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']\n                        elif crop == 'TOMATO': wv = (p_tomato if (7 <= age <= 10 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']"
assert s.count(OLD54_5) == 1, ('ANCHOR54_5', s.count(OLD54_5))
s = s.replace(OLD54_5, NEW54_5)
OLD54_6 = "                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):"
NEW54_6 = "                    elif crop == 'TOMATO' and yu > 0:\n                        T('HARVEST', (x, y), ['HARVEST'], yu * p_tomato * (0.95 if (yu >= 3 or age >= 11) else 0.6))\n                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):"
assert s.count(OLD54_6) == 1, ('ANCHOR54_6', s.count(OLD54_6))
s = s.replace(OLD54_6, NEW54_6)
OLD54_7 = "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:"
NEW54_7 = "                    elif crop == 'TOMATO' and 7 <= age <= 10 and fu < day:\n                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_tomato * 2.0 - p_fert, need='FERT')\n                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:"
assert s.count(OLD54_7) == 1, ('ANCHOR54_7', s.count(OLD54_7))
s = s.replace(OLD54_7, NEW54_7)
OLD54_8 = "'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0}"
NEW54_8 = "'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0, 'PLANT_TOMATO': seeds.get('TOMATO', 0) if day <= int(_P['tomato_last']) else 0}"
assert s.count(OLD54_8) == 1, ('ANCHOR54_8', s.count(OLD54_8))
s = s.replace(OLD54_8, NEW54_8)
OLD54_9 = "        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon}"
NEW54_9 = "        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon, 'TOMATO': p_tomato}"
assert s.count(OLD54_9) == 1, ('ANCHOR54_9', s.count(OLD54_9))
s = s.replace(OLD54_9, NEW54_9)
OLD54_10 = "        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat'])):"
NEW54_10 = "        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat']), ('TOMATO', _P['plant_tomato_v'])):"
assert s.count(OLD54_10) == 1, ('ANCHOR54_10', s.count(OLD54_10))
s = s.replace(OLD54_10, NEW54_10)
P.update({'tomato_mode': 0, 'tomato_shops_min': 2, 'tomato_n': 8, 'tomato_day': 14, 'tomato_last': 18, 'plant_tomato_v': 300.0})

# ===== REPS55: 番茄执行修补(对源文本替换, 默认关) =====
OLD55_0 = "                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))"
NEW55_0 = "                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))\n                        if crop == 'TOMATO' and _P['tomato_fert_plan'] and 7 <= age <= 10 and fu < day: crops_fert.append((x, y))"
assert s.count(OLD55_0) == 1, ('ANCHOR55_0', s.count(OLD55_0))
s = s.replace(OLD55_0, NEW55_0)
OLD55_1 = "    _tmrw_fert = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0"
NEW55_1 = "    _tmrw_fert = (sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0) + (sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'TOMATO' and (day + 1 - t.get('planted_day', day)) in (7, 10)) if _P['tomato_fert_plan'] else 0)"
assert s.count(OLD55_1) == 1, ('ANCHOR55_1', s.count(OLD55_1))
s = s.replace(OLD55_1, NEW55_1)
OLD55_2 = "    if _P['tomato_mode'] and day == int(_P['tomato_day']):"
NEW55_2 = "    if _P['tomato_mode'] and (day == int(_P['tomato_day']) or (_P['tomato_roll'] and int(_P['tomato_day']) <= day <= int(_P['tomato_last']))):"
assert s.count(OLD55_2) == 1, ('ANCHOR55_2', s.count(OLD55_2))
s = s.replace(OLD55_2, NEW55_2)
OLD55_3 = "            k = min(int(_P['tomato_n']), room)"
NEW55_3 = "            k = min(int(_P['tomato_n']) - ((sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'TOMATO') + seeds.get('TOMATO', 0)) if _P['tomato_roll'] else 0), room)"
assert s.count(OLD55_3) == 1, ('ANCHOR55_3', s.count(OLD55_3))
s = s.replace(OLD55_3, NEW55_3)
OLD55_4 = "    _wcap = _P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])"
NEW55_4 = "    _wcap = (_P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])) - (int(_P['tomato_wheat_cut']) if (_P['tomato_mode'] and int(_P['tomato_wheat_cut']) > 0 and day >= int(_P['tomato_day']) - 4 and sum(1 for s_ in ((obs.get('town', {}) or {}).get('unlocked_shops', []) or []) if s_ in ('PIZZA_SHOP', 'FARMERS_MARKET')) >= int(_P['tomato_wheat_shops'])) else 0)"
assert s.count(OLD55_4) == 1, ('ANCHOR55_4', s.count(OLD55_4))
s = s.replace(OLD55_4, NEW55_4)
P.update({'tomato_fert_plan': 0, 'tomato_roll': 0, 'tomato_wheat_cut': 0, 'tomato_wheat_shops': 2})
s = s.replace(m.group(0), '_P = ' + repr(P))

# @@KNOB_ASSERT@@ 新 REPS 段一律插在此行之前; 旋钮落地断言(坑 75)
_mP = re.search(r'^_P = (\{.*\})$', s, flags=re.M); _land = eval(_mP.group(1)); _miss = [k for k in P if k not in _land]; assert not _miss, ('knobs not landed', _miss)
ast.parse(s)
open(DST, 'w', encoding='utf-8').write(s)
print('wrote', DST, 'knobs', len(P), 'syntax ok')
