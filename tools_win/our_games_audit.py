# 自家提交的实盘对局细审(0904, USER:「你提交的也不仔细分析」): 对每局天梯回放, 双席并排: 逐日 钱/牛羊鹅/雇工/作物地/草/空, 卖出与买入, 动作构成,
# 莓产出夜 水/肥 覆盖, 未喂畜夜, DIG, d24 草; 输局标出「差距打开的那一天」. 用法: python our_games_audit.py D:\kaggle\data\ladder_55977538 [D:\...]
import json, glob, os, sys, collections
DAYS = (3, 6, 9, 12, 15, 18, 21, 24, 27, 29)
def snap(farm):
    an = collections.Counter(); cr = collections.Counter(); free = weeds = 0
    for row in farm['tiles']:
        for t in row:
            if t is None: free += 1
            elif isinstance(t, dict):
                if t.get('animal'): an[t['animal'][0]] += 1
                elif t.get('kind') == 'PLANT': cr[t.get('crop', '?')[0]] += 1
                elif t.get('kind') == 'WEED': weeds += 1
    return an, cr, free, weeds, len(farm.get('hands') or [])
def audit(rep, seat):
    steps = rep['steps']; acts = collections.Counter(); sold = collections.Counter(); rev = collections.Counter(); bought = collections.Counter()
    prod = fert = water = unfed = 0; day_rows = {}; harv = 0; prev = {}; plants = set()
    for t in range(len(steps)):
        o = steps[t][0]['observation']; f = o['farms'][seat]; day, hour = t // 24, t % 24; px = (o.get('market') or {}).get('prices') or {}
        A = steps[t][seat].get('action')
        if isinstance(A, dict):
            for u in [A.get('farmer')] + list(A.get('hands') or []):
                if u: k = str(u[0]).upper(); acts['MOVE' if k in ('NORTH', 'SOUTH', 'EAST', 'WEST') else k[:6]] += 1
            for od in (A.get('market') or []):
                k = str(od[0]).upper()
                try:
                    if k == 'SELL': sold[od[1]] += int(od[2]); rev[od[1]] += float(px.get(od[1], 0)) * int(od[2])
                    elif k in ('BUY_PRODUCT', 'BUY_SEED'): bought[od[1]] += int(od[2])
                except Exception: pass
        for y, row in enumerate(f['tiles']):
            for x, tt in enumerate(row):
                if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                    key = (x, y, tt.get('planted_day')); plants.add(key); yu = tt.get('yield_units', 0)
                    if key in prev and yu < prev[key]: harv += prev[key] - yu
                    prev[key] = yu
        if hour == 23:
            for row in f['tiles']:
                for tt in row:
                    if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                        age = day - tt.get('planted_day', day)
                        if age in (9, 11, 13, 15): prod += 1; fert += 1 if tt.get('fertilized_until_day', -1) >= day else 0; water += 1 if tt.get('watered_today') else 0
                    if isinstance(tt, dict) and tt.get('animal') and not tt.get('fed_today') and day > 0: unfed += 1
        if hour == 12 and day in DAYS: day_rows[day] = (round(f['money']),) + snap(f)
    return dict(acts=acts, sold=sold, rev=rev, bought=bought, prod=prod, fert=fert, water=water, unfed=unfed, days=day_rows, straw_pp=harv / max(1, len(plants)), money=float(rep['rewards'][seat] or 0))
for d in sys.argv[1:]:
    for fpath in sorted(glob.glob(os.path.join(d, '1*.json'))):
        rep = json.load(open(fpath)); names = rep['info'].get('TeamNames') or []; me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0)
        shops = list((rep['steps'][-1][0]['observation'].get('town') or {}).get('unlocked_shops') or [])
        R = {s: audit(rep, s) for s in (0, 1)}; won = R[me]['money'] > R[1 - me]['money']
        print('\n==== %s  %s vs %s  终局 我 %.0f | 对 %.0f  %s  店 %s' % (os.path.basename(fpath)[:-5], names[me], names[1 - me], R[me]['money'], R[1 - me]['money'], '胜' if won else '负', ''.join(s[0] for s in shops)))
        print('day | 钱 我|对 (差) | 牛/羊/鹅 我 | 对 | 人 我|对 | 麦/莓/瓜/番/草/空 我 | 对')
        gap_open = None
        for dd in DAYS:
            a = R[me]['days'].get(dd); b = R[1 - me]['days'].get(dd)
            if not a or not b: continue
            diff = a[0] - b[0]
            if gap_open is None and diff <= -3000: gap_open = dd
            fmt = lambda s: '%.0f/%.0f/%.0f' % (s[1].get('C', 0), s[1].get('S', 0), s[1].get('G', 0))
            crops = lambda s: '%d/%d/%d/%d/%d/%d' % (s[2].get('W', 0), s[2].get('S', 0), s[2].get('M', 0), s[2].get('T', 0), s[4], s[3])
            print('d%2d | %6d|%6d (%+6d) | %s | %s | %d|%d | %s | %s' % (dd, a[0], b[0], diff, fmt(a), fmt(b), a[5], b[5], crops(a), crops(b)))
        for s, lab in ((me, '我'), (1 - me, '对')):
            r = R[s]; ac = r['acts']
            print('  %s 卖 %s | 收入 %.0f | 买 %s' % (lab, {k: v for k, v in sorted(r['sold'].items())}, sum(r['rev'].values()), {k: v for k, v in sorted(r['bought'].items())}))
            print('     动作 MOVE %d WATER %d HARV %d PLANT %d FEED %d CARE %d COLL %d FERT %d DIG %d DROP %d PICKUP %d PASS %d | 莓产出夜 %d 肥 %.0f%% 水 %.0f%% 件/株 %.2f | 未喂夜 %d' % (
                ac['MOVE'], ac['WATER'], ac['HARVES'], ac['PLANT'], ac['FEED'], ac['CARE'], ac['COLLEC'], ac['FERTIL'], ac['DIG'], ac['DROP'], ac['PICKUP'], ac['PASS'], r['prod'], 100.0 * r['fert'] / max(1, r['prod']), 100.0 * r['water'] / max(1, r['prod']), r['straw_pp'], r['unfed']))
        print('  差距打开日(≤ −3k): %s' % (gap_open if gap_open else '未打开'))
