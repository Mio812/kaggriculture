# -*- coding: utf-8 -*-
# exec_gap_pool.py 加收入核算:每张卖单按当时市场库存逐件用引擎价格函数计价(成交后库存 +1, 地板价不加), 得每品收入与均价。
p = '/mnt/d/kaggle/kaggriculture/intent/exec_gap_pool.py'
s = open(p, encoding='utf-8').read()
old = """            if op.startswith('SELL') and item in P:
                q = max(0, min(q, int(hold.get(item, 0) or 0)))
                cur['sell'][P.index(item)] += q"""
new = """            if op.startswith('SELL') and item in P:
                q = max(0, min(q, int(hold.get(item, 0) or 0)))
                cur['sell'][P.index(item)] += q
                inv0 = int(((o.get('market') or {}).get('inventory') or {}).get(item, 10000) or 10000)
                rev = 0.0
                for _kq in range(q):                                  # 引擎卖价:逐件按当时库存计价, 成交后库存 +1(地板价不加)
                    px = MM.price(item, inv0); rev += px
                    if px > 1:
                        inv0 += 1
                cur['rev'][P.index(item)] += rev"""
assert old in s; s = s.replace(old, new)
old2 = """            cur = {'money': s['money'], 'crops': s['crops'], 'animals': s['animals'], 'quads': s['quads'], 'hires': 0, 'sell': [0] * 9, 'idle': 0, 'acts': 0, 'moves': 0, 'units': 0}"""
new2 = """            cur = {'money': s['money'], 'crops': s['crops'], 'animals': s['animals'], 'quads': s['quads'], 'hires': 0, 'sell': [0] * 9, 'rev': [0.0] * 9, 'idle': 0, 'acts': 0, 'moves': 0, 'units': 0}"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """    import kagsim, grand_arena as GA, strategy_ledger as SL"""
new3 = """    import kagsim, grand_arena as GA, strategy_ledger as SL, market_model as MM"""
assert old3 in s; s = s.replace(old3, new3)
old4 = """    print('季均卖量 候选 / 参照:', ' '.join('%s %.0f/%.0f' % (P[j][:4], t1[j], t2[j]) for j in range(9)))"""
new4 = """    print('季均卖量 候选 / 参照:', ' '.join('%s %.0f/%.0f' % (P[j][:4], t1[j], t2[j]) for j in range(9)))
    if 'rev' in R1[0]['days'][0] and 'rev' in R2[0]['days'][0]:
        v1 = [sum(r['days'][d]['rev'][j] for r in R1 for d in range(30)) / n for j in range(9)]
        v2 = [sum(r['days'][d]['rev'][j] for r in R2 for d in range(30)) / n for j in range(9)]
        print('季均收入k 候选 / 参照:', ' '.join('%s %.1f/%.1f' % (P[j][:4], v1[j] / 1000, v2[j] / 1000) for j in range(9)), '| 合计 %.1f/%.1f' % (sum(v1) / 1000, sum(v2) / 1000))
        print('均价 候选 / 参照:', ' '.join('%s %.0f/%.0f' % (P[j][:4], v1[j] / max(1, t1[j]), v2[j] / max(1, t2[j])) for j in range(9)))"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched exec_gap_pool: revenue accounting')
