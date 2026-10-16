# keiz 解剖报告. 口径:
#   单位-小时 = executor_lab/p1_walk.py (MOVE 归给该单位下一次 ACT; 日界清 pending; 719 决策)
#   经济 = Python 引擎逐笔钩子 (_commit_unit/_do_hire/_do_buy_land), 终钱逐位核对
#   产出 = kagsim telemetry produced_by_item (与 HARVEST 读格 yield_units 交叉验证一致)
import os, sys, json, glob, collections, statistics as st
D = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
EPS = ['105458810', '105475520', '105462264', '105451841', '105475530', '105468610']
ITEMS = ['STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'WHEAT', 'FERTILIZER', 'CARROT', 'TOMATO']
SHORT = {'STRAWBERRY': 'STRAW', 'FERTILIZER': 'FERT', 'CARROT': 'CARR', 'TOMATO': 'TOM'}
sh = lambda i: SHORT.get(i, i)
E = {}
for e in EPS:
    E[e] = {'x': json.load(open(os.path.join(D, e + '.json'))),
            't': json.load(open(os.path.join(D, e + '_trades.json'))),
            'h': json.load(open(os.path.join(D, e + '_hold.json')))}
    E[e]['me'] = E[e]['x']['me']
    E[e]['s'] = E[e]['x']['seat%d' % E[e]['me']]
    E[e]['o'] = E[e]['x']['seat%d' % (1 - E[e]['me'])]
    E[e]['tel'] = E[e]['x']['tel'][str(E[e]['me'])]
    E[e]['telo'] = E[e]['x']['tel'][str(1 - E[e]['me'])]
N = len(EPS)
M = lambda f: st.mean(f(E[e]) for e in EPS)
SEC = sys.argv[1] if len(sys.argv) > 1 else 'all'


def hdr(t):
    print('\n' + '=' * 108 + '\n' + t + '\n' + '=' * 108)


# ---------------------------------------------------------------- 0 概览
if SEC in ('all', '0'):
    hdr('0. 局面概览 — keiz (team 16767215), 6 局全部 vs Crop Dusta, 逐位重放一致 6/6')
    print('%-11s %5s %6s %8s %8s %5s %8s %8s %7s %7s' % ('ep', 'seat', 'rating', '我方钱', '对手钱', '胜', '卖件', '卖收入', '均价', '支出'))
    for e in EPS:
        x, tl, to = E[e]['x'], E[e]['tel'], E[e]['telo']
        me = E[e]['me']
        print('%-11s %5d %6s %8.0f %8.0f %5s %8d %8.0f %7.2f %8.0f' % (
            e, me, '-', x['final_rep'][me], x['final_rep'][1 - me], x['final_rep'][me] > x['final_rep'][1 - me],
            tl['sold_units'], tl['sell_revenue'], tl['sell_revenue'] / max(1, tl['sold_units']), tl['total_spend']))
    print('%-11s %5s %6s %8.0f %8.0f %5.2f %8.0f %8.0f %7.2f %8.0f' % (
        '均值', 0, '', M(lambda z: z['x']['final_rep'][z['me']]), M(lambda z: z['x']['final_rep'][1 - z['me']]),
        M(lambda z: 1.0 * (z['x']['final_rep'][z['me']] > z['x']['final_rep'][1 - z['me']])),
        M(lambda z: z['tel']['sold_units']), M(lambda z: z['tel']['sell_revenue']),
        M(lambda z: z['tel']['sell_revenue']) / M(lambda z: z['tel']['sold_units']), M(lambda z: z['tel']['total_spend'])))
    print('  对手(Crop Dusta)均值: 钱 %.0f | 卖件 %.0f 收入 %.0f 均价 %.2f 支出 %.0f' % (
        M(lambda z: z['x']['final_rep'][1 - z['me']]), M(lambda z: z['telo']['sold_units']),
        M(lambda z: z['telo']['sell_revenue']), M(lambda z: z['telo']['sell_revenue'] / max(1, z['telo']['sold_units'])),
        M(lambda z: z['telo']['total_spend'])))

# ---------------------------------------------------------------- 1 单位-小时
if SEC in ('all', '1'):
    hdr('1. 单位-小时台账 (口径 = p1_walk.py; 719 决策小时; MOVE 归给该单位下一次 ACT)')
    ALLK = set()
    for e in EPS:
        ALLK |= set(E[e]['s']['uh'])
    agg = lambda k: st.mean(E[e]['s']['uh'].get(k, 0) for e in EPS)
    tot = sum(agg(k) for k in ALLK)
    mv = sum(agg(k) for k in ALLK if k.startswith('MOVE'))
    ac = sum(agg(k) for k in ALLK if k.startswith('ACT'))
    ps = agg('PASS')
    print('%-24s %9s %7s   %9s' % ('类别', '均值/局', '%', '每局区间'))
    for k in sorted(ALLK, key=lambda k: -agg(k)):
        if agg(k) < 1.5:
            continue
        v = [E[e]['s']['uh'].get(k, 0) for e in EPS]
        print('%-24s %9.0f %6.1f%%   %4d-%-4d' % (k, agg(k), 100 * agg(k) / tot, min(v), max(v)))
    print('-' * 60)
    print('合计 单位-小时 %.0f | MOVE %.0f (%.1f%%) | ACT %.0f (%.1f%%) | PASS %.0f (%.1f%%)' % (
        tot, mv, 100 * mv / tot, ac, 100 * ac / tot, ps, 100 * ps / tot))
    print('  参考 r5s4: 单位-小时 7170 | MOVE 45.4% ACT 47.1% PASS 7.5%')
    print('  参考 vN22a: 单位-小时 7246 | MOVE 52.3% ACT 41.1% PASS 6.6%')
    print()
    print('ACT 明细(按种类, 均值/局):')
    acts = sorted([k[4:] for k in ALLK if k.startswith('ACT:')], key=lambda k: -agg('ACT:' + k))
    for k in acts:
        print('   %-20s %7.0f' % (k, agg('ACT:' + k)))
    print('   %-20s %7.0f' % ('(BUILD 合计)', sum(agg('ACT:' + k) for k in acts if k.startswith('BUILD'))))
    print()
    print('每趟路长(小时) 按目的动作 —— 「walk-hours per act」')
    print('%-22s %8s %7s %7s %6s %6s   | r5s4  vN22a' % ('目的', 'N趟/局', '均', '中位', 'p90', 'MOVE-h/局'))
    REF = {'CARE': (0.07, 0.88), 'COLLECT_FERTILIZER': (0.13, 0.49), 'FEED': (1.07, 1.27),
           'WATER': (1.49, 1.71), 'HARVEST': (0.76, 1.03), 'PLANT': (0.57, 1.37), 'PICKUP': (0.45, 0.17),
           'FERTILIZE': (1.81, 1.72), 'DROP': (3.57, 2.89), 'PLACE': (1.85, 2.13), 'DIG': (1.69, 1.53)}
    kinds = sorted({k for e in EPS for k in E[e]['s']['trips']},
                   key=lambda k: -sum(len(E[e]['s']['trips'].get(k, [])) for e in EPS))
    for k in kinds:
        v = [x for e in EPS for x in E[e]['s']['trips'].get(k, [])]
        if len(v) / N < 2:
            continue
        r = REF.get(k, (None, None))
        print('%-22s %8.0f %7.2f %7.1f %6.0f %6.0f   | %s %s' % (
            k, len(v) / N, st.mean(v), st.median(v), sorted(v)[int(0.9 * len(v)) - 1], agg('MOVE:' + k),
            ('%5.2f' % r[0]) if r[0] is not None else '    -', ('%5.2f' % r[1]) if r[1] is not None else '    -'))
    print()
    tot_n = 0.0; tot_h = 0.0; parts = []
    for k in sorted({kk for e in EPS for kk in E[e]['s']['shed']}):
        v = [x for e in EPS for x in E[e]['s']['shed'].get(k, [])]
        if not v:
            continue
        tot_n += len(v) / N; tot_h += sum(v) / N
        parts.append('%s %.0f趟 均%.2fh' % (k, len(v) / N, st.mean(v)))
    print('落脚在仓格的趟(物流): %.0f 趟/局 = %.1f/天, 走路 %.0f 单位-小时/局 (%.1f%% 的 MOVE)' % (tot_n, tot_n / 30.0, tot_h, 100 * tot_h / mv))
    print('   ' + '; '.join(parts))
    print('   参考 r5s4 463 趟/局 358 uh (11.0%) | vN22a 592 趟/局 458 uh (12.1%)')

# ---------------------------------------------------------------- 2 农场时刻表
if SEC in ('all', '2'):
    hdr('2. 农场时刻表 (每日 h12 快照; 均值 over 6 局)')
    DAYS = (0, 3, 5, 7, 10, 14, 20, 28)
    keys = [('COW', '牛'), ('SHEEP', '羊'), ('GOOSE', '鹅'), ('C_STRAWBERRY', '莓格'), ('C_WHEAT', '麦格'),
            ('C_MELON', '瓜格'), ('C_CARROT', '萝格'), ('C_TOMATO', '番格'), ('WEED', '草'),
            ('EMPTY_PASTURE', '空栏'), ('EMPTY_COOP', '空舍'), ('FREE', '空地')]
    print('%-8s %s' % ('day', ' '.join('%7d' % d for d in DAYS)))
    def line(lab, fn, fmt='%7.1f'):
        print('%-8s %s' % (lab, ' '.join((fmt % fn(d)) for d in DAYS)))
    line('工数', lambda d: st.mean(E[e]['s']['snap'][str(d)]['hands'] for e in EPS))
    line('象限', lambda d: st.mean(E[e]['s']['snap'][str(d)]['quad'] for e in EPS), '%7.2f')
    for k, lab in keys:
        line(lab, lambda d, k=k: st.mean(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for e in EPS))
    line('现金h12', lambda d: st.mean(E[e]['s']['snap'][str(d)]['money'] for e in EPS), '%7.0f')
    line('日末钱', lambda d: st.mean(E[e]['s']['money_end'][str(d)] for e in EPS), '%7.0f')
    line('仓存件', lambda d: st.mean(E[e]['s']['snap'][str(d)]['shed_total'] for e in EPS))
    print()
    print('每局区间 (min-max over 6 局), 关键格:')
    for k, lab in (('COW', '牛'), ('SHEEP', '羊'), ('GOOSE', '鹅'), ('C_STRAWBERRY', '莓格'), ('C_MELON', '瓜格'), ('C_WHEAT', '麦格')):
        print('   %-6s %s' % (lab, ' '.join('d%d:%d-%d' % (d, min(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for e in EPS),
                                                          max(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for e in EPS)) for d in DAYS)))
    print()
    print('建筑 (BUILD_PASTURE/BUILD_COOP 的发出时刻与该格到仓的曼哈顿距离):')
    print('%-11s %-14s %s' % ('ep', 'kind', 'day(hour)@dist'))
    for e in EPS:
        bs = E[e]['s']['builds']
        for kind in ('BUILD_PASTURE', 'BUILD_COOP'):
            v = [b for b in bs if b['kind'] == kind]
            if not v:
                continue
            byd = collections.Counter(b['day'] for b in v)
            print('%-11s %-14s n=%-3d 均dist %.2f | 日分布 %s' % (
                e, kind, len(v), st.mean(b['dshed'] for b in v),
                ' '.join('d%d:%d' % (d, c) for d, c in sorted(byd.items())[:12])))
    allb = [b for e in EPS for b in E[e]['s']['builds']]
    for kind in ('BUILD_PASTURE', 'BUILD_COOP'):
        v = [b for b in allb if b['kind'] == kind]
        if not v:
            continue
        dd = collections.Counter(b['dshed'] for b in v)
        print('  %s 合计 %.1f 次/局, 均 dist %.2f, dist 分布 %s, 首次 d%.1f' % (
            kind, len(v) / N, st.mean(b['dshed'] for b in v), dict(sorted(dd.items())),
            st.mean(min(b['day'] for b in E[e]['s']['builds'] if b['kind'] == kind) for e in EPS if any(b['kind'] == kind for b in E[e]['s']['builds']))))
    print('  买地日: ' + ' | '.join('%s %s' % (e, E[e]['s']['land_day']) for e in EPS))
