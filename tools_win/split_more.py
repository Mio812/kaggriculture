# 未切过的维度: A 同局同物品成交价  B 每畜日产出按物种  C 雇工/买地时间线  D 现金断流  E 肥料流   (我 | 对)  用法: python split_more.py SUB [SUB2 ...]
import json, glob, collections, sys, statistics as st
SUBS = sys.argv[1:] or ['55963377']
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}
C = {s: collections.Counter() for s in ('me', 'op')}; PQ = {s: collections.defaultdict(float) for s in ('me', 'op')}; n = 0
def q_of(mo):
    try: return int(mo[2])
    except Exception: return 0
for SUB in SUBS:
    for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % SUB)):
        rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']; names = info.get('TeamNames') or []
        me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0); n += 1
        for t in range(len(steps) - 1):
            d, h = divmod(t, 24); o = steps[t][0]['observation']; farms = o['farms']; px = (o.get('market') or {}).get('prices') or {}
            for s, seat in (('me', me), ('op', 1 - me)):
                f_ = farms[seat]; tiles = f_['tiles']; A = steps[t + 1][seat].get('action') or {}
                units = [tuple(f_['farmer'])] + [tuple(x) for x in (f_.get('hands') or [])]
                # A 成交价(下单时价, 近似) + E 肥料买卖
                for mo in (A.get('market') or []):
                    if not mo or len(mo) < 2: continue
                    if mo[0] == 'SELL' and len(mo) >= 3:
                        q = q_of(mo); C[s]['sold_' + mo[1]] += q; PQ[s]['pq_' + mo[1]] += q * float(px.get(mo[1], 0))
                    if mo[0] == 'BUY_PRODUCT' and len(mo) >= 3 and mo[1] == 'FERTILIZER': C[s]['fert_bought'] += q_of(mo)
                    if mo[0] == 'BUY_LAND': C[s]['land_d%02d' % d] += 1; C[s]['land_n'] += 1
                # B 动物动作  E 施肥/收肥
                for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                    if not ac or ui >= len(units): continue
                    ux, uy = units[ui]; tt = tiles[uy][ux] if 0 <= uy < 10 and 0 <= ux < 10 else None
                    if ac[0] == 'HARVEST' and isinstance(tt, dict) and tt.get('animal'): C[s]['hu_' + tt['animal']] += tt.get('yield_units', 0)
                    if ac[0] == 'FERTILIZE': C[s]['fert_used'] += 1
                    if ac[0] == 'COLLECT_FERTILIZER': C[s]['fert_collected'] += 1
                if h == 12:
                    C[s]['hands_d%02d' % d] += len(f_.get('hands') or []); C[s]['quad_d%02d' % d] += len(f_.get('unlocked_quadrants') or [])
                if h == 22:
                    for row in tiles:
                        for tt in row:
                            if isinstance(tt, dict) and tt.get('animal'):
                                sp = tt['animal']; C[s]['ad_' + sp] += 1
                                if tt.get('fed_today'): C[s]['fed_' + sp] += 1
                                if tt.get('fed_today') and tt.get('cared_today'): C[s]['fc_' + sp] += 1
                                if tt.get('yield_units', 0) >= MAXH[sp]: C[s]['stall_' + sp] += 1
                # D 现金断流
                if float(f_.get('money', 0)) < 50: C[s]['broke_h_d%02d' % (d // 6 * 6)] += 1
print('sub %s: %d 局 每局均值 (我 | 对)' % ('+'.join(SUBS), n))
print('A 同局成交: 物品  单位/局  均价(我|对)')
for it in ('STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG', 'FERTILIZER'):
    a, b = C['me']['sold_' + it], C['op']['sold_' + it]
    print('   %-10s %6.1f|%6.1f  $%5.1f|$%5.1f  收入 %6.0f|%6.0f' % (it, a / n, b / n, PQ['me']['pq_' + it] / max(1, a), PQ['op']['pq_' + it] / max(1, b), PQ['me']['pq_' + it] / n, PQ['op']['pq_' + it] / n))
print('B 每畜日产出: 物种  畜日/局  喂食率  喂+照料率  封顶率  产出单位/局  单位/畜日  单位/喂日')
for sp in ('COW', 'SHEEP', 'GOOSE'):
    r = []
    for s in ('me', 'op'):
        ad = C[s]['ad_' + sp]; r.append((ad / n, 100 * C[s]['fed_' + sp] / max(1, ad), 100 * C[s]['fc_' + sp] / max(1, ad), 100 * C[s]['stall_' + sp] / max(1, ad), C[s]['hu_' + sp] / n, C[s]['hu_' + sp] / max(1, ad), C[s]['hu_' + sp] / max(1, C[s]['fed_' + sp])))
    print('   %-6s ' % sp + ' | '.join('%5.0f %4.0f%% %4.0f%% %4.0f%% %6.1f %.2f %.2f' % x for x in r))
print('C 雇工数(h12) 逐日: ' + ' '.join('d%d %.1f|%.1f' % (d, C['me']['hands_d%02d' % d] / n, C['op']['hands_d%02d' % d] / n) for d in (0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 29)))
print('  象限数(h12) 逐日: ' + ' '.join('d%d %.2f|%.2f' % (d, C['me']['quad_d%02d' % d] / n, C['op']['quad_d%02d' % d] / n) for d in (0, 3, 5, 7, 9, 11, 13, 15, 20, 25)))
print('  买地日分布(对手): ' + ' '.join('d%s %.2f' % (k[-2:], C['op'][k] / n) for k in sorted(k for k in C['op'] if k.startswith('land_d'))) + '  | 我: ' + ' '.join('d%s %.2f' % (k[-2:], C['me'][k] / n) for k in sorted(k for k in C['me'] if k.startswith('land_d'))))
print('D 现金<$50 小时/局 按 6 天段: ' + '  '.join('d%02d %.0f|%.0f' % (b, C['me']['broke_h_d%02d' % b] / n, C['op']['broke_h_d%02d' % b] / n) for b in range(0, 30, 6)))
print('E 肥料/局: 收 %.0f|%.0f  买 %.0f|%.0f  施 %.0f|%.0f  卖 %.0f|%.0f' % (C['me']['fert_collected'] / n, C['op']['fert_collected'] / n, C['me']['fert_bought'] / n, C['op']['fert_bought'] / n, C['me']['fert_used'] / n, C['op']['fert_used'] / n, C['me']['sold_FERTILIZER'] / n, C['op']['sold_FERTILIZER'] / n))
