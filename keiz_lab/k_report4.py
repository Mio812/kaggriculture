# 补测 2: 库存滞留(含买入) / 对手反应(修分母) / 畜群存活与喂食覆盖
import os, sys, json, collections, statistics as st
D = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
EPS = ['105458810', '105475520', '105462264', '105451841', '105475530', '105468610']
ITEMS = ['STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'WHEAT', 'FERTILIZER', 'CARROT', 'TOMATO']
SHORT = {'STRAWBERRY': 'STRAW', 'FERTILIZER': 'FERT', 'CARROT': 'CARR', 'TOMATO': 'TOM'}
sh = lambda i: SHORT.get(i, i)
E = {}
for e in EPS:
    x = json.load(open(os.path.join(D, e + '.json')))
    m = x['me']
    E[e] = {'x': x, 't': json.load(open(os.path.join(D, e + '_trades.json'))),
            'n': json.load(open(os.path.join(D, e + '_noop.json'))),
            'me': m, 's': x['seat%d' % m], 'o': x['seat%d' % (1 - m)],
            'tel': x['tel'][str(m)], 'telo': x['tel'][str(1 - m)]}
N = len(EPS)
trades = lambda e, p=None: [t for t in E[e]['t']['trades'] if t[1] == (E[e]['me'] if p is None else p)]


def hdr(t):
    print('\n' + '=' * 108 + '\n' + t + '\n' + '=' * 108)


hdr('C2. 库存滞留 (供给曲线 = 产出 + 买入; FIFO 配对到卖出)')
print('%-6s %10s %10s %11s %10s' % ('品', '均滞留h', '中位延迟h', 'p90延迟h', '峰值持仓'))
for it in ITEMS:
    per = []; med = []; p90 = []; pk = []
    for e in EPS:
        buys = collections.Counter()
        for t in trades(e):
            if t[2] == 'BUY_PRODUCT' and t[3] == it:
                buys[t[0]] += 1
        rows = E[e]['s']['mkt']
        cp = cs = area = peak = 0
        pq = collections.deque(); lags = []
        for r in rows:
            si = r['d'] * 24 + r['h']
            p = r['prod'].get(it, 0) + buys.get(si, 0)
            s_ = r['sold'].get(it, 0)
            if p:
                pq.append([si, p])
            k = s_
            while k > 0 and pq:
                take = min(k, pq[0][1])
                lags += [si - pq[0][0]] * take
                pq[0][1] -= take; k -= take
                if pq[0][1] == 0:
                    pq.popleft()
            cp += p; cs += s_; area += cp - cs; peak = max(peak, cp - cs)
        if cs:
            per.append(area / cs); pk.append(peak)
            med.append(st.median(lags) if lags else 0)
            p90.append(sorted(lags)[int(.9 * len(lags)) - 1] if lags else 0)
    if not per:
        continue
    print('%-6s %10.1f %10.1f %11.0f %10.1f' % (sh(it), st.mean(per), st.mean(med), st.mean(p90), st.mean(pk)))

hdr('E2. 对手供给的反应 (分档: 对手当日卖该品件数三分位; 分母 = keiz 当日自产)')
print('%-6s %-8s %5s %8s %8s %8s %8s %9s %10s' % ('品', '档', 'n日', '对手卖', 'keiz产', 'keiz卖', '卖/产', '当日均价', '次日卖/产'))
for it in ITEMS:
    obs = []
    for e in EPS:
        z = E[e]
        ks = [z['s']['sold_day'].get(str(d), {}).get(it, 0) for d in range(30)]
        pd_ = [z['s']['prod_day'].get(str(d), {}).get(it, 0) for d in range(30)]
        os_ = [z['o']['sold_day'].get(str(d), {}).get(it, 0) for d in range(30)]
        px = collections.defaultdict(list)
        for r in z['s']['mkt']:
            px[r['d']].append(r['px'][it])
        for d in range(29):
            if pd_[d] or ks[d]:
                obs.append((os_[d], pd_[d], ks[d], ks[d + 1], pd_[d + 1], st.mean(px[d])))
    if len(obs) < 20:
        continue
    s_ = sorted(o[0] for o in obs)
    loq, hiq = s_[len(s_) // 3], s_[2 * len(s_) // 3]
    for lab, g in (('对手少卖', [o for o in obs if o[0] <= loq]), ('对手多卖', [o for o in obs if o[0] > hiq])):
        if not g:
            continue
        nx = sum(o[4] for o in g)
        print('%-6s %-8s %5d %8.1f %8.1f %8.1f %7.0f%% %9.1f %9s' % (
            sh(it), lab, len(g), st.mean(o[0] for o in g), st.mean(o[1] for o in g), st.mean(o[2] for o in g),
            100 * sum(o[2] for o in g) / max(1e-9, sum(o[1] for o in g)), st.mean(o[5] for o in g),
            ('%.0f%%' % (100 * sum(o[3] for o in g) / nx)) if nx >= 5 else 'n/a'))

hdr('F. 畜群存活与喂食覆盖')
print('%-8s %s' % ('day', ' '.join('%4d' % d for d in range(0, 30, 2))))
for k, lab in (('COW', '牛'), ('SHEEP', '羊'), ('GOOSE', '鹅')):
    print('%-8s %s' % (lab, ' '.join('%4.1f' % st.mean(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for e in EPS) for d in range(0, 30, 2))))
print('%-8s %s' % ('空栏舍', ' '.join('%4.1f' % st.mean(E[e]['s']['snap'][str(d)]['tiles'].get('EMPTY_PASTURE', 0) +
      E[e]['s']['snap'][str(d)]['tiles'].get('EMPTY_COOP', 0) for e in EPS) for d in range(0, 30, 2))))
tot_pl = collections.Counter()
for e in EPS:
    for _d, v in E[e]['s']['place_day'].items():
        for it, c in v.items():
            if it in ('COW', 'SHEEP', 'GOOSE'):
                tot_pl[it] += c
peak = st.mean(max(sum(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE')) for d in range(30)) for e in EPS)
endn = st.mean(sum(E[e]['s']['snap']['29']['tiles'].get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE')) for e in EPS)
placed = sum(tot_pl.values()) / N
print()
print('放畜 %.1f 头/局 (%s) | 峰值同场 %.1f | d29 在场 %.1f ⇒ 逃跑(连续 2 日未喂) %.1f 头/局' % (
    placed, ' '.join('%s%.1f' % (k, v / N) for k, v in tot_pl.items()), peak, endn, placed - endn))
ad = st.mean(sum(sum(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE')) for d in range(30)) for e in EPS)
fe = st.mean(E[e]['n']['cnt'].get('%d|FEED' % E[e]['me'], [0, 0])[1] for e in EPS)
ca = st.mean(E[e]['n']['cnt'].get('%d|CARE' % E[e]['me'], [0, 0])[1] for e in EPS)
co = st.mean(E[e]['n']['cnt'].get('%d|COLLECT_FERTILIZER' % E[e]['me'], [0, 0])[1] for e in EPS)
print('动物-日(h12 口径) %.0f | 生效 FEED %.0f (覆盖 %.0f%%) | 生效 CARE %.0f (%.0f%%) | 生效 COLLECT %.0f (%.0f%%)' % (
    ad, fe, 100 * fe / ad, ca, 100 * ca / ad, co, 100 * co / ad))
print('对手(Crop Dusta): 生效 FEED %.0f CARE %.0f COLLECT %.0f' % (
    st.mean(E[e]['n']['cnt'].get('%d|FEED' % (1 - E[e]['me']), [0, 0])[1] for e in EPS),
    st.mean(E[e]['n']['cnt'].get('%d|CARE' % (1 - E[e]['me']), [0, 0])[1] for e in EPS),
    st.mean(E[e]['n']['cnt'].get('%d|COLLECT_FERTILIZER' % (1 - E[e]['me']), [0, 0])[1] for e in EPS)))
print()
print('逐局 放畜/峰值/d29: ' + ' | '.join('%s %d/%d/%d' % (
    e, sum(sum(v.get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE')) for v in E[e]['s']['place_day'].values()),
    max(sum(E[e]['s']['snap'][str(d)]['tiles'].get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE')) for d in range(30)),
    sum(E[e]['s']['snap']['29']['tiles'].get(k, 0) for k in ('COW', 'SHEEP', 'GOOSE'))) for e in EPS))
