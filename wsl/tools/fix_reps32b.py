# 修 REPS32 的作用域 bug: 生成器里 NEW32 是 repr 形式, 用 repr 形式的锚点替换
p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)
bad = "            inv0 = int(mkinv.get(it, 10000)); sup_turn = float(_SUP.get(it, 0.0)) / 24.0 if 'SUP' in dir() or True else 0.0" + NL + "            try: sup_turn = float(_SUP.get(it, 0.0)) / 24.0" + NL + "            except Exception: sup_turn = 0.0"
good = "            inv0 = int(mkinv.get(it, 10000))" + NL + "            try: sup_turn = float(_SUP_EARLY.get(it, 0.0)) / 24.0" + NL + "            except Exception: sup_turn = 0.0"
rb, rg = repr(bad)[1:-1], repr(good)[1:-1]   # 去掉外层引号后的转义文本, 与生成器里 repr(new) 的内容一致
assert s.count(rb) == 1, ('bad anchor', s.count(rb))
s = s.replace(rb, rg)
a2 = "    sells, buys = [], []" + NL + "    est = [0.0]" + NL + "    def sell_all(item, keep=0):"
b2 = NL.join([
    "    sells, buys = [], []",
    "    est = [0.0]",
    "    def _sup_of(farm_tiles):",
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
    "    _SUP_EARLY = _sup_of(tiles)",
    "    if len(obs['farms']) > 1:",
    "        for k_, v_ in _sup_of(obs['farms'][1 - p]['tiles']).items(): _SUP_EARLY[k_] += v_",
    "    def sell_all(item, keep=0):",
])
# 这段在生成器的 NEW(原始市场段, r'''...''' 原文)里, 不是 repr 形式
assert s.count(a2) == 1, ('a2 anchor', s.count(a2))
s = s.replace(a2, b2)
open(p, 'w', encoding='utf-8').write(s)
print('REPS32 scope fixed')
