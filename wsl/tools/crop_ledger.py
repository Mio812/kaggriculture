# 逐株台账: python crop_ledger.py A.py B.py seed [CROP]
# 每株(莓/麦/瓜): 种下日, 结束日, 原因(死/到期/在场), 收获件数(yield_units 下降之和), 产出夜命中(莓: age 9/11/13/15 夜 浇水&施肥 / 只浇 / 未浇), 麦: 窗内浇水次数
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
CROP = sys.argv[4] if len(sys.argv) > 4 else 'STRAWBERRY'
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
led = {0: {}, 1: {}}   # (x,y,planted) -> dict
def scan(o, seat, day, hour, prev):
    f = o['farms'][seat]; cur = {}
    for y, row in enumerate(f['tiles']):
        for x, t in enumerate(row):
            if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == CROP:
                key = (x, y, t['planted_day']); cur[key] = t
                L = led[seat].setdefault(key, {'planted': t['planted_day'], 'end': None, 'why': '在场', 'harv': 0, 'last_yu': 0, 'nights': [], 'win_water': 0})
                yu = t.get('yield_units', 0)
                if yu < L['last_yu']: L['harv'] += L['last_yu'] - yu
                L['last_yu'] = yu
                if hour == 23:
                    age = day - t['planted_day']
                    fu = t.get('fertilized_until_day', -1); w = t.get('watered_today', False)
                    if CROP == 'STRAWBERRY' and age >= 9 and (age - 9) % 2 == 0 and (age - 9) // 2 < 4:
                        L['nights'].append('F' if (w and fu >= day) else ('w' if w else '-'))
                    if CROP == 'WHEAT' and 2 <= age <= 4 and w: L['win_water'] += (2 if fu >= day else 1)
                    if CROP == 'MELON' and 6 <= age <= 12 and w: L['win_water'] += (2 if fu >= day else 1)
    for key in list(prev.keys()):
        if key not in cur:
            L = led[seat][key]
            if L['end'] is None:
                L['end'] = day; t0 = prev[key]
                L['harv'] += L['last_yu'] if False else 0
                L['why'] = '死' if t0.get('consecutive_unwatered', 0) >= 1 and not t0.get('watered_today', False) and CROP == 'STRAWBERRY' and (day - t0['planted_day']) < 17 else '收完/到期'
    return cur
prev = {0: {}, 1: {}}
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    d, h = si // 24, si % 24
    prev[0] = scan(o0, 0, d, h, prev[0]); prev[1] = scan(o1, 1, d, h, prev[1])
    g.step(a.agent(o0), b.agent(o1))
for seat, name in ((0, A), (1, B)):
    rows = list(led[seat].values())
    if not rows: print('== %s: 无 %s' % (name, CROP)); continue
    tot_harv = sum(r['harv'] for r in rows); died = sum(1 for r in rows if r['why'] == '死')
    by_day = collections.Counter(r['planted'] for r in rows)
    print('== %s 席 %d %s: 株 %d(死 %d) 收获 %d 件 = %.2f/株 | 种下日分布 %s' % (name, seat, CROP, len(rows), died, tot_harv, tot_harv / len(rows), dict(sorted(by_day.items()))))
    if CROP == 'STRAWBERRY':
        nights = collections.Counter(c for r in rows for c in r['nights'])
        n_nights = sum(nights.values())
        print('   产出夜 %d: 浇+施肥 F %d (%.0f%%)  只浇 w %d  未浇 - %d;  死株的种下日: %s' % (n_nights, nights['F'], 100.0 * nights['F'] / max(1, n_nights), nights['w'], nights['-'], sorted(r['planted'] for r in rows if r['why'] == '死')[:20]))
        hd = collections.Counter(min(r['harv'], 9) for r in rows)
        print('   每株收获件数分布: %s' % dict(sorted(hd.items())))
    else:
        ww = collections.Counter(min(r['win_water'], 9) for r in rows)
        print('   窗内加产浇水计数分布(含施肥×2): %s' % dict(sorted(ww.items())))
        hd = collections.Counter(min(r['harv'], 9) for r in rows)
        print('   每株收获件数分布: %s' % dict(sorted(hd.items())))
