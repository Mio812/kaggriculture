p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# (1) 预测价: 用引擎价格函数 _price(item, inv) 在「预测库存」上取价; 预测库存 = 现库存 + (我方日产 + 对手日产 − 城镇日耗) × px_horizon 天
old_px = "    def px(it, d):" + NL + "        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35"
new_px = NL.join([
 "    # 动态博弈(USER 0903): 价格不是常数. 供给 = 我方 + 对手(农场可见)日产, 需求 = 城镇日耗(中心 1 + 每店 6, 单品店 12); 预测库存 = 现库存 + (供−需)×px_horizon; 预测价 = 引擎价格函数在预测库存上的值",
 "    _shops_f = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
 "    _cnt = lambda names: sum(1 for s_ in _shops_f if s_ in names)",
 "    _DEM = {'MILK': 1 + 6 * _cnt(('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')), 'WOOL': 1 + 12 * _cnt(('YARN_STORE',)), 'EGG': 1 + 6 * _cnt(('BAKERY', 'BRUNCH_SPOT')),",
 "            'STRAWBERRY': 1 + 6 * _cnt(('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')), 'WHEAT': 1 + 6 * _cnt(('BAKERY', 'PIZZA_SHOP', 'ICE_CREAM_SHOP', 'FARMERS_MARKET')), 'MELON': 1 + 6 * _cnt(('FARMERS_MARKET', 'SMOOTHIE_SHOP')), 'FERTILIZER': 1 + 12 * _cnt(('PET_CAFE',))}",
 "    def _daily_supply(farm_tiles):",
 "        c = {'MILK': 0.0, 'WOOL': 0.0, 'EGG': 0.0, 'STRAWBERRY': 0.0, 'WHEAT': 0.0, 'MELON': 0.0, 'FERTILIZER': 0.0}",
 "        for row in farm_tiles:",
 "            for t in row:",
 "                if not isinstance(t, dict): continue",
 "                an = t.get('animal')",
 "                if an == 'COW': c['MILK'] += 1.5; c['FERTILIZER'] += 1",
 "                elif an == 'SHEEP': c['WOOL'] += 4.0 / 3; c['FERTILIZER'] += 1",
 "                elif an == 'GOOSE': c['EGG'] += 2.0; c['FERTILIZER'] += 1",
 "                elif t.get('kind') == 'PLANT':",
 "                    cr = t.get('crop')",
 "                    if cr == 'STRAWBERRY': c['STRAWBERRY'] += 0.8",
 "                    elif cr == 'WHEAT': c['WHEAT'] += 1.0",
 "                    elif cr == 'MELON': c['MELON'] += 0.5",
 "        return c",
 "    _SUP = _daily_supply(tiles)",
 "    if len(obs['farms']) > 1:",
 "        _SO = _daily_supply(obs['farms'][1 - p]['tiles'])",
 "        for k_ in _SUP: _SUP[k_] += _SO.get(k_, 0.0)",
 "    def px_forecast(it, d):",
 "        inv_now = float(mkinv.get(it, 10000)); flow = _SUP.get(it, 0.0) - _DEM.get(it, 1)",
 "        inv_f = max(0.0, inv_now + flow * _P['px_horizon'])",
 "        return float(_price(it, int(inv_f)))",
 "    def px(it, d):",
 "        if _P['px_forecast']: return max(1.0, px_forecast(it, d))",
 "        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35",
])
# (2) 卖出持有: 库存在减少(供 < 需, 价格会涨)且现价 < 预测价×ratio 且仓不满 → 先不卖(夜里/仓压/收官除外). 需要在 sell_all 之前定义: 用 hook 在 sell_now 判定处
old_sell = "        if _sell_now:" + NL + "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)"
new_sell = NL.join([
 "        def _hold(it):",
 "            if not _P['sell_hold_mode'] or hour >= 20 or day >= 28: return False",
 "            if sum(shed.values()) >= _P['sell_hold_cap']: return False",
 "            _shops_h = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
 "            _dem = {'STRAWBERRY': ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'), 'MILK': ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP'), 'WOOL': ('YARN_STORE',), 'EGG': ('BAKERY', 'BRUNCH_SPOT'), 'MELON': ('FARMERS_MARKET', 'SMOOTHIE_SHOP')}",
 "            D_ = 1 + (12 if it == 'WOOL' else 6) * sum(1 for s_ in _shops_h if s_ in _dem.get(it, ()))",
 "            inv_now = float(mkinv.get(it, 10000)); now_px = float(mkpx.get(it, 0))",
 "            # 无对手日产信息时用市场库存趋势: 昨日同小时价 vs 现价 (hh 历史)",
 "            hh = (_PX.get('hh') or {}).get(it) or []",
 "            fut = float(_price(it, int(max(0.0, inv_now - D_ * _P['px_horizon']))))   # 若无人再卖, 城镇消耗 D_×horizon 后的价",
 "            return now_px < fut * _P['sell_hold_ratio']",
 "        if _sell_now:",
 "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):",
 "                if not _hold(it): sell_all(it)",
])
seg = NL.join([
 "# ===== 动态价格: 预测价估值 + 涨价前持有(fix_reps29) =====",
 "OLD29 = [" + repr(old_px) + ", " + repr(old_sell) + "]",
 "NEW29 = [" + repr(new_px) + ", " + repr(new_sell) + "]",
 "for a_, b_ in zip(OLD29, NEW29):",
 "    assert s.count(a_) == 1, ('ANCHOR29', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'px_forecast': 0, 'px_horizon': 1.0, 'sell_hold_mode': 0, 'sell_hold_ratio': 0.8, 'sell_hold_cap': 60})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'herd_slack': 1.5})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'herd_slack': 1.5})")
open(p, 'w', encoding='utf-8').write(s); print('REPS29 added')
