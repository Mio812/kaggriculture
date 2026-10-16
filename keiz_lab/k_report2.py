# keiz 解剖报告 第 3-6 节 (经济 / 市场 / 雇工 / 空转审计)
import os, sys, json, collections, statistics as st
D = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
EPS = ['105458810', '105475520', '105462264', '105451841', '105475530', '105468610']
ITEMS = ['STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'WHEAT', 'FERTILIZER', 'CARROT', 'TOMATO']
SHORT = {'STRAWBERRY': 'STRAW', 'FERTILIZER': 'FERT', 'CARROT': 'CARR', 'TOMATO': 'TOM', 'MELON': 'MELON'}
sh = lambda i: SHORT.get(i, i)
E = {}
for e in EPS:
    x = json.load(open(os.path.join(D, e + '.json')))
    E[e] = {'x': x, 't': json.load(open(os.path.join(D, e + '_trades.json'))),
            'h': json.load(open(os.path.join(D, e + '_hold.json'))),
            'n': json.load(open(os.path.join(D, e + '_noop.json')))}
    m = x['me']
    E[e].update({'me': m, 's': x['seat%d' % m], 'o': x['seat%d' % (1 - m)],
                 'tel': x['tel'][str(m)], 'telo': x['tel'][str(1 - m)]})
N = len(EPS)
M = lambda f: st.mean(f(E[e]) for e in EPS)
SEC = sys.argv[1] if len(sys.argv) > 1 else 'all'


def hdr(t):
    print('\n' + '=' * 108 + '\n' + t + '\n' + '=' * 108)


def trades(e, pid=None):
    z = E[e]
    p = z['me'] if pid is None else pid
    return [t for t in z['t']['trades'] if t[1] == p]


# ---------------------------------------------------------------- 3 经济
if SEC in ('all', '3'):
    hdr('3. 经济台账 (逐笔钩子; 终钱恒等式 3000+卖−支 = 回放终钱, 6/6 对上)')
    print('%-6s %8s %8s %8s %9s %9s %8s %8s' % ('品', '产出', '卖出', '买入', '成交额$', '均实价', '未卖', '占收入%'))
    tot = collections.Counter()
    prod_m = {}; sold_m = {}; rev_m = {}; buy_m = {}; buyd_m = {}
    for it in ITEMS:
        pr = st.mean(E[e]['tel']['produced_by_item'][it] for e in EPS)
        so = st.mean(E[e]['tel']['sold_by_item'][it] for e in EPS)
        rv = st.mean(sum(t[4] for t in trades(e) if t[2] == 'SELL' and t[3] == it) for e in EPS)
        bq = st.mean(sum(1 for t in trades(e) if t[2] == 'BUY_PRODUCT' and t[3] == it) for e in EPS)
        bd = st.mean(sum(t[4] for t in trades(e) if t[2] == 'BUY_PRODUCT' and t[3] == it) for e in EPS)
        prod_m[it], sold_m[it], rev_m[it], buy_m[it], buyd_m[it] = pr, so, rv, bq, bd
    TREV = sum(rev_m.values())
    for it in ITEMS:
        if prod_m[it] + sold_m[it] + buy_m[it] < 0.5:
            continue
        print('%-6s %8.1f %8.1f %8.1f %9.0f %9.2f %8.1f %7.1f%%' % (
            sh(it), prod_m[it], sold_m[it], buy_m[it], rev_m[it],
            rev_m[it] / max(1e-9, sold_m[it]), prod_m[it] + buy_m[it] - sold_m[it], 100 * rev_m[it] / TREV))
    print('%-6s %8.1f %8.1f %8.1f %9.0f %9.2f' % ('合计', sum(prod_m.values()), sum(sold_m.values()),
          sum(buy_m.values()), TREV, TREV / sum(sold_m.values())))
    print('  丢弃(仓满) %.1f 件/局 %s | 死单(卖空仓) %.1f 件/局' % (
        M(lambda z: z['tel']['shed_discarded_units']),
        {sh(k): round(st.mean(E[e]['tel']['discarded_by_item'][k] for e in EPS), 1) for k in ITEMS
         if st.mean(E[e]['tel']['discarded_by_item'][k] for e in EPS) > 0.4},
        M(lambda z: z['tel']['sell_dead_units'])))
    print()
    print('支出分类 (逐笔, 均值/局):')
    cats = [('HIRE', '雇工'), ('BUY_ANIMAL', '买畜'), ('BUY_SEED', '买种'), ('BUY_PRODUCT', '买货'), ('BUY_LAND', '买地')]
    tsp = M(lambda z: z['tel']['total_spend'])
    for op, lab in cats:
        d = st.mean(sum(t[4] for t in trades(e) if t[2] == op) for e in EPS)
        n_ = st.mean(sum(1 for t in trades(e) if t[2] == op) for e in EPS)
        det = collections.Counter()
        for e in EPS:
            for t in trades(e):
                if t[2] == op:
                    det[t[3]] += 1
        print('  %-6s $%8.0f (%4.1f%%)  n=%6.1f   %s' % (lab, d, 100 * d / tsp, n_,
              ' '.join('%s×%.1f' % (sh(k), v / N) for k, v in det.most_common())))
    print('  %-6s $%8.0f' % ('合计', tsp))
    print('  参考 r5s4: 支出 30.0k(雇工 5.9k) | vN22a: 见第 6 节')
    print()
    fert_app = st.mean(E[e]['s']['uh'].get('ACT:FERTILIZE', 0) for e in EPS)
    fert_app_ok = st.mean(E[e]['n']['cnt'].get('%d|FERTILIZE' % E[e]['me'], [0, 0])[1] for e in EPS)
    print('肥: 产出(捡) %.1f + 买 %.1f = %.1f 件/局 | 施用(生效) %.1f | 卖 %.1f | 施用/总供给 %.0f%%' % (
        prod_m['FERTILIZER'], buy_m['FERTILIZER'], prod_m['FERTILIZER'] + buy_m['FERTILIZER'],
        fert_app_ok, sold_m['FERTILIZER'],
        100 * fert_app_ok / max(1e-9, prod_m['FERTILIZER'] + buy_m['FERTILIZER'])))
    print('  (发出 FERTILIZE 动作 %.1f 次, 生效 %.1f 次)  参考 r5s4 卖肥 355' % (fert_app, fert_app_ok))
    print()
    print('逐局 (卖件 / 收入 / 均价 / 支出 / 终钱):')
    for e in EPS:
        z = E[e]
        print('  %-11s %6d  $%7.0f  %6.2f  $%7.0f  $%7.0f' % (e, z['tel']['sold_units'], z['tel']['sell_revenue'],
              z['tel']['sell_revenue'] / z['tel']['sold_units'], z['tel']['total_spend'], z['x']['final_rep'][z['me']]))

# ---------------------------------------------------------------- 4 市场
if SEC in ('all', '4'):
    hdr('4. 市场行为')
    print('(a) 卖出时刻 — 逐笔成交的小时分布 (均值/局, 24 小时)')
    print('%-6s %s  %7s' % ('品', ' '.join('%4d' % h for h in range(24)), '合计'))
    HH = {}
    for it in ITEMS:
        v = [0.0] * 24
        for e in EPS:
            for t in trades(e):
                if t[2] == 'SELL' and t[3] == it:
                    v[t[0] % 24] += 1.0 / N
        HH[it] = v
        if sum(v) < 1:
            continue
        print('%-6s %s  %7.0f' % (sh(it), ' '.join('%4.0f' % x for x in v), sum(v)))
    allv = [sum(HH[it][h] for it in ITEMS) for h in range(24)]
    print('%-6s %s  %7.0f' % ('全部', ' '.join('%4.0f' % x for x in allv), sum(allv)))
    print('  h0-h7 %.0f%% | h8-h15 %.0f%% | h16-h23 %.0f%% | 有成交的小时数 %.0f/719' % (
        100 * sum(allv[:8]) / sum(allv), 100 * sum(allv[8:16]) / sum(allv), 100 * sum(allv[16:]) / sum(allv),
        M(lambda z: len({t[0] for t in z['t']['trades'] if t[1] == z['me'] and t[2] == 'SELL'}))))
    print()
    print('(b) 逐日卖出件数 (均值/局)')
    print('%-6s %s' % ('day', ' '.join('%4d' % d for d in range(30))))
    for it in ITEMS:
        v = [st.mean(E[e]['s']['sold_day'].get(str(d), {}).get(it, 0) for e in EPS) for d in range(30)]
        if sum(v) < 5:
            continue
        print('%-6s %s' % (sh(it), ' '.join('%4.0f' % x for x in v)))
    v = [st.mean(sum(E[e]['s']['sold_day'].get(str(d), {}).values()) for e in EPS) for d in range(30)]
    print('%-6s %s' % ('全部', ' '.join('%4.0f' % x for x in v)))
    rv = [st.mean(E[e]['s']['rev_day'].get(str(d), 0) for e in EPS) for d in range(30)]
    print('%-6s %s' % ('收入k', ' '.join('%4.1f' % (x / 1000) for x in rv)))
    print()
    print('(c) 首个西瓜日 — 逐小时 收获 vs 卖出')
    for e in EPS:
        z = E[e]
        rows = z['s']['mkt']
        md = min((r['d'] for r in rows if r['prod'].get('MELON')), default=None)
        if md is None:
            print('  %s 无西瓜' % e); continue
        pr = [0] * 24; so = [0] * 24; hd = [0] * 24
        for r in rows:
            if r['d'] == md:
                pr[r['h']] = r['prod'].get('MELON', 0)
                so[r['h']] = r['sold'].get('MELON', 0)
                hd[r['h']] = r['shed'].get('MELON', 0)
        px0 = [r['px']['MELON'] for r in rows if r['d'] == md]
        totd = sum(r['prod'].get('MELON', 0) for r in rows if r['d'] == md)
        print('  %s d%-2d 收 %2d 卖 %2d 价 %d→%d' % (e, md, totd, sum(so), px0[0], px0[-1]))
        print('       收: %s' % ' '.join('%2d' % x for x in pr))
        print('       卖: %s' % ' '.join('%2d' % x for x in so))
        print('       仓: %s' % ' '.join('%2d' % x for x in hd))
    print()
    print('(d) 惜售检验 — 每小时「仓里有货但没卖」 (仓 = SELL 唯一货源)')
    print('%-6s %8s %9s %9s %10s %10s %10s' % ('品', '有货小时', '均持仓', '清仓率', '低价档卖率', '中价档', '高价档'))
    for it in ITEMS:
        rows = [(r['shed'].get(it, 0), r['sold'].get(it, 0), r['px'][it]) for e in EPS for r in E[e]['s']['mkt']]
        pos = [r for r in rows if r[0] > 0]
        if len(pos) < 30:
            continue
        pxs = sorted(r[2] for r in pos)
        lo, hi = pxs[len(pxs) // 3], pxs[2 * len(pxs) // 3]
        def rate(sub):
            return (sum(r[1] for r in sub) / max(1e-9, sum(r[0] for r in sub))) if sub else 0
        a = [r for r in pos if r[2] <= lo]; b = [r for r in pos if lo < r[2] <= hi]; c = [r for r in pos if r[2] > hi]
        clear = sum(1 for r in pos if r[1] >= r[0]) / len(pos)
        print('%-6s %8.0f %9.2f %8.0f%% %9.0f%% %9.0f%% %9.0f%%' % (
            sh(it), len(pos) / N, st.mean(r[0] for r in pos), 100 * clear,
            100 * rate(a), 100 * rate(b), 100 * rate(c)))
    print('  (「卖率」= 该价格档内 卖出件数/小时初仓存件数; 清仓率 = 该小时把仓里这品全卖光的比例)')
    print()
    print('(e) 对手供给的反应 — 按日, 对手当日卖出该品件数分三档, 看 keiz 当日与次日的卖率')
    print('%-6s %10s %10s %10s %10s %10s %10s' % ('品', '对手少卖日', '对手多卖日', '当日keiz卖', '当日keiz卖', '次日keiz卖', '次日keiz卖'))
    for it in ITEMS:
        obs = []
        for e in EPS:
            z = E[e]
            ks = [z['s']['sold_day'].get(str(d), {}).get(it, 0) for d in range(30)]
            os_ = [z['o']['sold_day'].get(str(d), {}).get(it, 0) for d in range(30)]
            avail = [0] * 30
            for r in z['s']['mkt']:
                avail[r['d']] = max(avail[r['d']], r['shed'].get(it, 0))
            for d in range(29):
                obs.append((os_[d], ks[d], ks[d + 1], avail[d], avail[d + 1]))
        obs = [o for o in obs if o[3] > 0]
        if len(obs) < 30:
            continue
        s_ = sorted(o[0] for o in obs)
        loq, hiq = s_[len(s_) // 3], s_[2 * len(s_) // 3]
        A = [o for o in obs if o[0] <= loq]; B = [o for o in obs if o[0] > hiq]
        f = lambda g, i, j: sum(o[i] for o in g) / max(1e-9, sum(o[j] for o in g))
        print('%-6s %10.1f %10.1f %9.0f%% %9.0f%% %9.0f%% %9.0f%%' % (
            sh(it), st.mean(o[0] for o in A), st.mean(o[0] for o in B),
            100 * f(A, 1, 3), 100 * f(B, 1, 3), 100 * f(A, 2, 4), 100 * f(B, 2, 4)))
    print('  (第 3/4 列 = 当日卖出/当日峰值仓存; 第 5/6 列 = 次日卖出/次日峰值仓存)')
    print()
    print('(f) 市场存量与实价 — 每品 期末市场存量 与 首/末四分位实价')
    print('%-6s %10s %10s %9s %9s %9s' % ('品', '起市存', '末市存', 'Q1均价', 'Q4均价', '全局均价'))
    for it in ITEMS:
        v = [t for e in EPS for t in trades(e) if t[2] == 'SELL' and t[3] == it]
        if len(v) < 6 * 5:
            continue
        v.sort(key=lambda t: t[0])
        q = len(v) // 4
        i0 = st.mean(E[e]['s']['mkt'][0]['inv'][it] for e in EPS)
        i1 = st.mean(E[e]['s']['mkt'][-1]['inv'][it] for e in EPS)
        print('%-6s %10.0f %10.0f %9.1f %9.1f %9.1f' % (sh(it), i0, i1,
              st.mean(t[4] for t in v[:q]), st.mean(t[4] for t in v[-q:]), st.mean(t[4] for t in v)))

# ---------------------------------------------------------------- 5 雇工
if SEC in ('all', '5'):
    hdr('5. 雇工')
    print('%-8s %s' % ('day', ' '.join('%4d' % d for d in range(0, 30))))
    def hnoon(e, d):
        for r in E[e]['h']['rows'][str(E[e]['me'])]:
            if r['d'] == d and r['h'] == 12:
                return r['hands']
        return 0
    def hmax(e, d):
        return max([r['hands'] for r in E[e]['h']['rows'][str(E[e]['me'])] if r['d'] == d] or [0])
    print('%-8s %s' % ('正午工', ' '.join('%4.1f' % st.mean(hnoon(e, d) for e in EPS) for d in range(30))))
    print('%-8s %s' % ('峰值工', ' '.join('%4.1f' % st.mean(hmax(e, d) for e in EPS) for d in range(30))))
    hd = [st.mean(sum(t[4] for t in trades(e) if t[2] == 'HIRE' and t[0] // 24 == d) for e in EPS) for d in range(30)]
    print('%-8s %s' % ('雇费$', ' '.join('%4.0f' % x for x in hd)))
    hn = [st.mean(sum(1 for t in trades(e) if t[2] == 'HIRE' and t[0] // 24 == d) for e in EPS) for d in range(30)]
    print('%-8s %s' % ('雇次', ' '.join('%4.1f' % x for x in hn)))
    print()
    print('工-日合计(正午口径) %.0f | 峰值口径 %.0f | hire_paid $%.0f | $/工-日 %.1f | 雇次/局 %.0f' % (
        st.mean(sum(hnoon(e, d) for d in range(30)) for e in EPS),
        st.mean(sum(hmax(e, d) for d in range(30)) for e in EPS),
        M(lambda z: z['tel']['hire_paid']),
        M(lambda z: z['tel']['hire_paid']) / max(1e-9, st.mean(sum(hnoon(e, d) for d in range(30)) for e in EPS)),
        sum(hn)))
    print('  参考 r5s4 工-日 285 hire $5722 $/工-日 20.1 | vN22a 工-日 296 hire $5056 $/工-日 17.1')
    print('  逐局峰值工数 d29: ' + ' '.join('%s:%d' % (e, hmax(e, 29)) for e in EPS))

# ---------------------------------------------------------------- 6 空转审计
if SEC in ('all', '6'):
    hdr('6. 动作有效率 (钩 _apply_unit_action: 执行前/后 格子·背包·仓·种子·位置 无变化 = 空转)')
    ops = set()
    for e in EPS:
        for k in E[e]['n']['cnt']:
            ops.add(k.split('|')[1])
    rows = []
    for op in ops:
        n_ = st.mean(E[e]['n']['cnt'].get('%d|%s' % (E[e]['me'], op), [0, 0])[0] for e in EPS)
        ok = st.mean(E[e]['n']['cnt'].get('%d|%s' % (E[e]['me'], op), [0, 0])[1] for e in EPS)
        no_ = st.mean(E[e]['o' if False else 'n']['cnt'].get('%d|%s' % (1 - E[e]['me'], op), [0, 0])[0] for e in EPS)
        oko = st.mean(E[e]['n']['cnt'].get('%d|%s' % (1 - E[e]['me'], op), [0, 0])[1] for e in EPS)
        rows.append((op, n_, ok, no_, oko))
    rows.sort(key=lambda r: -(r[1] - r[2]))
    print('%-20s %9s %9s %8s   |%9s %9s %8s' % ('动作', 'keiz发出', '生效', '空转', '对手发出', '生效', '空转'))
    wast = 0.0
    for op, n_, ok, no_, oko in rows:
        if n_ < 1 and no_ < 1:
            continue
        wast += n_ - ok
        print('%-20s %9.0f %9.0f %7.0f%%   |%9.0f %9.0f %7.0f%%' % (
            op, n_, ok, 100 * (n_ - ok) / max(1e-9, n_), no_, oko, 100 * (no_ - oko) / max(1e-9, no_)))
    tn = sum(r[1] for r in rows); tk = sum(r[2] for r in rows)
    on = sum(r[3] for r in rows); oo = sum(r[4] for r in rows)
    print('-' * 80)
    print('合计 keiz 发出 %.0f 生效 %.0f 空转 %.0f (%.1f%%) | 对手 发出 %.0f 生效 %.0f 空转 %.0f (%.1f%%)' % (
        tn, tk, tn - tk, 100 * (tn - tk) / tn, on, oo, on - oo, 100 * (on - oo) / on))
    print('注: PLANT 被引擎 _allowed() 在种子不足时整批换成 PASS, 故钩子看到的 PLANT 次数 < 回放里发出的 PLANT 次数;')
    print('    回放发出的 ACT:PLANT = %.0f, 钩子收到 %.0f ⇒ 因缺种被拦 %.0f 次/局' % (
        st.mean(E[e]['s']['uh'].get('ACT:PLANT', 0) for e in EPS),
        st.mean(E[e]['n']['cnt'].get('%d|PLANT' % E[e]['me'], [0, 0])[0] for e in EPS),
        st.mean(E[e]['s']['uh'].get('ACT:PLANT', 0) for e in EPS) - st.mean(E[e]['n']['cnt'].get('%d|PLANT' % E[e]['me'], [0, 0])[0] for e in EPS)))
    print()
    print('PLACE 的两条语义 (源码 377-416): ①站在匹配空结构上 + 背包有该动物 ⇒ 放畜; ②站在仓格 ⇒ 定量卸货 N 件.')
    pl = collections.Counter(); plq = collections.Counter()
    for e in EPS:
        for r in E[e]['h']['rows'][str(E[e]['me'])]:
            pass
    for e in EPS:
        x = E[e]['s']
        for k, v in x['place_day'].items():
            for it, c in v.items():
                pl[it] += c
    print('  PLACE 目标物分布 (均值/局): ' + ' '.join('%s×%.1f' % (sh(k), v / N) for k, v in pl.most_common()))
