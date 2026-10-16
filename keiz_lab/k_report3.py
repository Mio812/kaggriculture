# 补测: 开局确定性 / 库存滞留时间 / 日界弃走 / 物质平衡 / 对手供给反应(换分母)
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
            'h': json.load(open(os.path.join(D, e + '_hold.json'))),
            'n': json.load(open(os.path.join(D, e + '_noop.json'))),
            'me': m, 's': x['seat%d' % m], 'o': x['seat%d' % (1 - m)],
            'tel': x['tel'][str(m)], 'telo': x['tel'][str(1 - m)]}
N = len(EPS)
M = lambda f: st.mean(f(E[e]) for e in EPS)
trades = lambda e, p=None: [t for t in E[e]['t']['trades'] if t[1] == (E[e]['me'] if p is None else p)]


def hdr(t):
    print('\n' + '=' * 108 + '\n' + t + '\n' + '=' * 108)


# ---- A 开局确定性: 逐局比对动作流
hdr('A. 开局确定性 — 6 局(6 个不同 seed, 同一对手 Crop Dusta)的 keiz 动作流两两比对')
raw = {}
for e in EPS:
    rep = json.load(open('/mnt/d/kaggle/data/live_gold/%s.json' % e, encoding='utf-8'))
    m = E[e]['me']
    raw[e] = [json.dumps(rep['steps'][t][m].get('action'), sort_keys=True) for t in range(1, 720)]
    del rep
base = raw[EPS[0]]
print('%-11s %s' % ('vs ' + EPS[0], '首次分歧步(=第几个小时) / 分歧日'))
for e in EPS[1:]:
    v = raw[e]
    df = next((i for i in range(719) if v[i] != base[i]), None)
    print('  %-11s 首次分歧 step %s (d%s h%s) | 前 240 步(d0-d9)一致率 %.1f%% | 全局一致率 %.1f%%' % (
        e, df, df // 24 if df is not None else '-', df % 24 if df is not None else '-',
        100 * sum(1 for i in range(240) if v[i] == base[i]) / 240,
        100 * sum(1 for i in range(719) if v[i] == base[i]) / 719))
agree = [100 * sum(1 for e in EPS[1:] if raw[e][i] == base[i]) / 5 for i in range(719)]
print('  逐日「与 %s 相同动作」的比例: ' % EPS[0])
print('   ' + ' '.join('d%d:%.0f%%' % (d, st.mean(agree[d * 24:(d + 1) * 24])) for d in range(0, 30, 2)))
del raw

# ---- B 物质平衡
hdr('B. 物质平衡 (产出 + 买入 − 卖出 − 自用 − 丢弃 = 残存), 均值/局')
feed_ok = st.mean(E[e]['n']['cnt'].get('%d|FEED' % E[e]['me'], [0, 0])[1] for e in EPS)
fert_ok = st.mean(E[e]['n']['cnt'].get('%d|FERTILIZE' % E[e]['me'], [0, 0])[1] for e in EPS)
print('%-6s %8s %8s %8s %9s %8s %8s' % ('品', '产出', '买入', '卖出', '自用', '丢弃', '残存'))
for it in ITEMS:
    pr = st.mean(E[e]['tel']['produced_by_item'][it] for e in EPS)
    so = st.mean(E[e]['tel']['sold_by_item'][it] for e in EPS)
    di = st.mean(E[e]['tel']['discarded_by_item'][it] for e in EPS)
    bq = st.mean(sum(1 for t in trades(e) if t[2] == 'BUY_PRODUCT' and t[3] == it) for e in EPS)
    use = feed_ok if it == 'WHEAT' else (fert_ok if it == 'FERTILIZER' else 0)
    if pr + bq < 0.5:
        continue
    print('%-6s %8.1f %8.1f %8.1f %9.1f %8.1f %8.1f' % (sh(it), pr, bq, so, use, di, pr + bq - so - use - di))
print('  (WHEAT 自用 = 生效 FEED 次数 x1; FERTILIZER 自用 = 生效 FERTILIZE 次数 x1)')

# ---- C 库存滞留时间 (Little)
hdr('C. 库存滞留 — 每件货从产出到卖出平均等多久 (小时). 用累计产出/累计卖出曲线积分')
print('%-6s %10s %10s %10s' % ('品', '均滞留h', '峰值持仓', '产出→售出中位延迟h'))
for it in ITEMS:
    per = []
    med = []
    for e in EPS:
        rows = E[e]['s']['mkt']
        cp = 0; cs = 0; area = 0; peak = 0
        pq = collections.deque()
        lags = []
        for r in rows:
            p = r['prod'].get(it, 0); s_ = r['sold'].get(it, 0)
            if p:
                pq.append([r['d'] * 24 + r['h'], p])
            k = s_
            while k > 0 and pq:
                take = min(k, pq[0][1])
                lags += [r['d'] * 24 + r['h'] - pq[0][0]] * take
                pq[0][1] -= take
                k -= take
                if pq[0][1] == 0:
                    pq.popleft()
            cp += p; cs += s_
            area += cp - cs
            peak = max(peak, cp - cs)
        tot = cs
        if tot:
            per.append(area / tot)
            peak_ = peak
            med.append((peak_, st.median(lags) if lags else 0))
    if not per:
        continue
    print('%-6s %10.1f %10.1f %10.1f' % (sh(it), st.mean(per), st.mean(m[0] for m in med), st.mean(m[1] for m in med)))

# ---- D 日界弃走
hdr('D. 日界弃走 — 单位在 h23 结束时仍在路上(该趟永远到不了), 单位-小时/局')
tot_ab = []
for e in EPS:
    rep = None
    pend = {}
    ab = 0
    ab_day = collections.Counter()
    rows = E[e]['h']['rows'][str(E[e]['me'])]
    # 用动作流重算 pending
    r2 = json.load(open('/mnt/d/kaggle/data/live_gold/%s.json' % e, encoding='utf-8'))
    m = E[e]['me']
    MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
    for si in range(719):
        d, h = divmod(si, 24)
        if h == 0:
            ab += sum(pend.values())
            ab_day[d - 1] += sum(pend.values())
            pend = {}
        a = r2['steps'][si + 1][m].get('action') or {}
        for ui, u in enumerate([a.get('farmer')] + list(a.get('hands') or [])):
            if not u:
                pend.pop(ui, None); continue
            if u[0] in MOVES:
                pend[ui] = pend.get(ui, 0) + 1
            else:
                pend.pop(ui, None)
    ab += sum(pend.values())
    tot_ab.append(ab)
    del r2
print('keiz 日界弃走 %.0f 单位-小时/局 (区间 %d-%d) = 全部单位-小时的 %.1f%%' % (
    st.mean(tot_ab), min(tot_ab), max(tot_ab), 100 * st.mean(tot_ab) / 7527))
print('  (p1_walk 的口径在 h0 把 pending 清零而不计, 故第 1 节的 MOVE 份额 48.5%% 是「已结趟」的口径;')
print('   算上弃走后 keiz 的原始份额 = MOVE %.1f%% / ACT %.1f%% / PASS %.1f%%)' % (
    100 * 3826 / 7527, 100 * 3384 / 7527, 100 * 315 / 7527))

# ---- E 对手供给反应(换分母: 用 keiz 自己当日产出)
hdr('E. 对手供给的反应 — 按日分档 (分母换成 keiz 当日自产 + 昨日残存)')
print('%-6s %8s %8s %9s %9s %9s %9s %9s' % ('品', 'n日', '对手卖', 'keiz产', 'keiz卖', '卖/产', '均价', '次日卖/产'))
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
        print('%-6s %8d %8.1f %9.1f %9.1f %8.0f%% %9.1f %8.0f%%   %s' % (
            sh(it), len(g), st.mean(o[0] for o in g), st.mean(o[1] for o in g), st.mean(o[2] for o in g),
            100 * sum(o[2] for o in g) / max(1e-9, sum(o[1] for o in g)), st.mean(o[5] for o in g),
            100 * sum(o[3] for o in g) / max(1e-9, sum(o[4] for o in g)), lab))
