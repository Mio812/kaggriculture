# -*- coding: utf-8 -*-
# 0929 规则表:读 rule_extract 的 JSONL, 输出「状态 → 决策」规则(顶端 vs 我方), 以及同局配对(顶端赢家 − 输家 / 我方 − 天梯对手)。
#   用法: python intent/rule_tables.py <top.jsonl,...> <ours.jsonl,...>
import sys, json, collections, statistics as st

MASK = {'BAKERY': {'EGG': 1, 'WHEAT': 1}, 'BRUNCH_SPOT': {'EGG': 1, 'WHEAT': 1, 'STRAWBERRY': 1}, 'FARMERS_MARKET': {'WHEAT': 1, 'CARROT': 1, 'TOMATO': 1, 'STRAWBERRY': 1},
        'ICE_CREAM_SHOP': {'STRAWBERRY': 1, 'MILK': 1, 'WHEAT': 1}, 'PET_CAFE': {'CARROT': 2}, 'PIZZA_SHOP': {'MILK': 1, 'TOMATO': 1, 'WHEAT': 1},
        'SMOOTHIE_SHOP': {'STRAWBERRY': 1, 'MILK': 1}, 'YARN_STORE': {'WOOL': 2}}
ANIMAL_PROD = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')


def load(paths):
    R = []
    for p in paths.split(','):
        for ln in open(p):
            try: R.append(json.loads(ln))
            except Exception: pass
    return R


def demand(r, day):
    shops = r['shops'].get(str(day)) or r['shops'].get(str(day - day % 3)) or []
    d = collections.Counter()
    for s in shops:
        for k, v in MASK.get(s, {}).items(): d[k] += v
    return d


def g(r, day, *keys, default=0):
    x = r['snap'].get(str(day))
    for k in keys:
        if not isinstance(x, dict): return default
        x = x.get(k)
    return x if x is not None else default


def mean(v): v = [x for x in v if x is not None]; return (sum(v) / len(v)) if v else float('nan')


def slope(xs, ys):
    if len(xs) < 3: return float('nan')
    mx, my = mean(xs), mean(ys); vx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx if vx else float('nan')


def groups(R):
    G = collections.defaultdict(list)
    for r in R:
        src = r['src']
        G['top' if src == 'top' else ('ours' if src in ('ladder_ours', 'sim_ours') else ('opp' if src in ('ladder_opp',) else src))].append(r)
    return G


def section(title): print('\n==== ' + title)


if __name__ == '__main__':
    R = load(sys.argv[1]) + load(sys.argv[2]); G = groups(R)
    order = [k for k in ('top', 'opp', 'ours', 'sim_opp') if G.get(k)]
    print('样本:', {k: len(G[k]) for k in order})
    # R1 畜群按需求
    section('R1 畜群 × 需求(第 15 天畜数, 按第 12 天前开店需求分组;斜率 = 每多 1 份需求多养几只)')
    for a, prod in ANIMAL_PROD.items():
        for k in order:
            rs = G[k]; xs = [min(demand(r, 12)[prod], 3) for r in rs]; ys = [g(r, 15, 'an', a) for r in rs]
            by = collections.defaultdict(list)
            for x, y in zip(xs, ys): by[x].append(y)
            print('  %-5s %-7s %s | 斜率 %+.2f' % (a, k, ' '.join('需求%d:%.1f(n=%d)' % (x, mean(v), len(v)) for x, v in sorted(by.items())), slope(xs, ys)))
    # R2 畜群规模随时间 + 购畜时点
    section('R2 畜群规模(各日畜总数)与购畜请求时点(按日累计的买畜请求件数)')
    for k in order:
        rs = G[k]
        tot = [mean([sum((g(r, d, 'an') or {}).values()) for r in rs]) for d in (3, 6, 9, 12, 15, 18, 21, 24)]
        buys = [mean([sum(((r['daily'][d] or {}).get('animal') or {}).values()) for r in rs if r['daily'][d]]) for d in range(0, 24)]
        cum = []; c = 0
        for b in buys: c += b if b == b else 0; cum.append(c)
        print('  %-7s 畜总数 d3/6/9/12/15/18/21/24: %s | 买畜请求累计 d0/3/6/9/12/15/18/21: %s' % (k, ' '.join('%.1f' % x for x in tot), ' '.join('%.1f' % cum[d] for d in (0, 3, 6, 9, 12, 15, 18, 21))))
    # R3 作物按需求
    section('R3 作物格 × 需求(第 18 天该作物格数, 按第 18 天该作物需求分组)')
    for c in CROPS:
        for k in order:
            rs = G[k]; xs = [min(demand(r, 18)[c], 4) for r in rs]; ys = [g(r, 18, 'crop', c) for r in rs]
            by = collections.defaultdict(list)
            for x, y in zip(xs, ys): by[x].append(y)
            print('  %-10s %-7s %s | 斜率 %+.2f' % (c, k, ' '.join('需求%d:%.1f(n=%d)' % (x, mean(v), len(v)) for x, v in sorted(by.items())), slope(xs, ys)))
    # R4 饲料自给
    section('R4 饲料:麦格 / 畜 与 买麦(件 / 畜 / 天)')
    for k in order:
        rs = G[k]; row = []
        for d in (9, 12, 18, 24):
            row.append('d%d 麦格/畜 %.2f' % (d, mean([g(r, d, 'crop', 'WHEAT') / max(1, sum((g(r, d, 'an') or {}).values())) for r in rs])))
        bw = mean([sum(((r['daily'][d] or {}).get('buyp') or {}).get('WHEAT', 0) for d in range(6, 27) if r['daily'][d]) / 21.0 / max(1, sum((g(r, 15, 'an') or {}).values())) for r in rs])
        print('  %-7s %s | d6-26 买麦 %.2f 件/畜/天' % (k, ' · '.join(row), bw))
    # R5 买地
    section('R5 买地时点(第 k 块地首次出现的日, 中位数;- = 多数没买)')
    for k in order:
        rs = G[k]; res = []
        for q in (2, 3, 4):
            ds = []
            for r in rs:
                hit = next((d for d in (1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 29) if g(r, d, 'quads') >= q), None)
                ds.append(hit)
            got = [x for x in ds if x is not None]
            res.append('第%d块 %s(买到 %.0f%%)' % (q, ('d%d' % st.median(got)) if got else '-', 100 * len(got) / len(ds)))
        print('  %-7s %s' % (k, ' · '.join(res)))
    # R6 劳力
    section('R6 劳力:单位数 / 天、生产动作 / 天、空转率;单位 ÷(畜 + 作物格)')
    for k in order:
        rs = G[k]; row = []
        for a, b in ((1, 6), (6, 12), (12, 18), (18, 24), (24, 29)):
            u = mean([mean([(r['daily'][d] or {}).get('units') for d in range(a, b) if r['daily'][d]]) for r in rs])
            p = mean([mean([(r['daily'][d] or {}).get('prod') for d in range(a, b) if r['daily'][d]]) for r in rs])
            i = mean([sum((r['daily'][d] or {}).get('idle', 0) for d in range(a, b) if r['daily'][d]) / max(1, sum(sum((r['daily'][d] or {}).get(x, 0) for x in ('mv', 'idle', 'prod')) for d in range(a, b) if r['daily'][d])) for r in rs])
            row.append('d%d-%d 单位 %.1f 生产 %.0f 空转 %.0f%%' % (a, b - 1, u, p, 100 * i))
        ld = mean([mean([(r['daily'][d] or {}).get('units') for d in range(12, 18) if r['daily'][d]]) / max(1, sum((g(r, 15, 'an') or {}).values()) + g(r, 15, 'ncrop')) for r in rs])
        print('  %-7s %s | d12-17 单位/(畜+作物格) %.3f' % (k, ' · '.join(row), ld))
    # R7 卖法
    section('R7 卖法:每品 卖出件 / 均价÷基准 / 最后 3 天占比 / ≥基准价占比')
    for it in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER'):
        for k in order:
            rs = [r for r in G[k] if it in r['sales']]
            if not rs: continue
            print('  %-10s %-7s 卖 %5.0f 件(%3.0f%% 的局卖)| 均价 %.2f× 基准 | 末 3 天 %.0f%% | ≥基准 %.0f%%' % (
                it, k, mean([r['sales'][it]['q'] for r in rs]), 100 * len(rs) / len(G[k]), mean([r['sales'][it]['rel'] for r in rs]),
                100 * mean([r['sales'][it]['late_frac'] for r in rs]), 100 * mean([r['sales'][it]['ge_base_frac'] for r in rs])))
    # R8 施肥
    section('R8 施肥:作物施肥覆盖率(施肥中格 ÷ 作物格)与每天施肥动作;卖肥件数')
    for k in order:
        rs = G[k]
        cov = ' '.join('d%d %.0f%%' % (d, 100 * mean([g(r, d, 'fert') / max(1, g(r, d, 'ncrop')) for r in rs])) for d in (9, 12, 18, 24))
        fz = mean([mean([((r['daily'][d] or {}).get('ops') or {}).get('FERTILIZE', 0) for d in range(6, 27) if r['daily'][d]]) for r in rs])
        cf = mean([mean([((r['daily'][d] or {}).get('ops') or {}).get('COLLECT_FERTILIZER', 0) for d in range(6, 27) if r['daily'][d]]) for r in rs])
        sf = mean([(r['sales'].get('FERTILIZER') or {}).get('q', 0) for r in rs])
        print('  %-7s 覆盖 %s | 施肥 %.1f / 取肥 %.1f 次每天 | 卖肥 %.0f 件' % (k, cov, fz, cf, sf))
    # R9 资金曲线
    section('R9 现金曲线(各日 0 时现金)与终局')
    for k in order:
        rs = G[k]
        print('  %-7s %s | 终局 %.0f' % (k, ' '.join('d%d %.0f' % (d, mean([g(r, d, 'money') for r in rs])) for d in (6, 12, 18, 24, 29)), mean([r['final'] for r in rs])))
    # R10 同局配对
    def pair_diff(rows_a, rows_b, label):
        pairs = list(zip(rows_a, rows_b))
        if not pairs: return
        section('R10 同局配对:%s(%d 对;正 = 前者多)' % (label, len(pairs)))
        feats = {
            'd12 畜': lambda r: sum((g(r, 12, 'an') or {}).values()), 'd15 畜': lambda r: sum((g(r, 15, 'an') or {}).values()),
            'd15 鹅': lambda r: g(r, 15, 'an', 'GOOSE'), 'd15 牛': lambda r: g(r, 15, 'an', 'COW'), 'd15 羊': lambda r: g(r, 15, 'an', 'SHEEP'),
            'd12 作物格': lambda r: g(r, 12, 'ncrop'), 'd18 作物格': lambda r: g(r, 18, 'ncrop'), 'd12 麦格': lambda r: g(r, 12, 'crop', 'WHEAT'),
            'd18 莓格': lambda r: g(r, 18, 'crop', 'STRAWBERRY'), 'd18 番茄格': lambda r: g(r, 18, 'crop', 'TOMATO'),
            'd12 地块': lambda r: g(r, 12, 'quads'), 'd9 地块': lambda r: g(r, 9, 'quads'),
            'd12-17 单位/天': lambda r: mean([(r['daily'][d] or {}).get('units') for d in range(12, 18) if r['daily'][d]]),
            'd6-11 单位/天': lambda r: mean([(r['daily'][d] or {}).get('units') for d in range(6, 12) if r['daily'][d]]),
            'd18 施肥覆盖': lambda r: g(r, 18, 'fert') / max(1, g(r, 18, 'ncrop')),
            '需求匹配(畜)': lambda r: sum(g(r, 15, 'an', a) * min(demand(r, 12)[p], 3) for a, p in ANIMAL_PROD.items()) / max(1, sum((g(r, 15, 'an') or {}).values())),
            '无需求畜占比': lambda r: sum(g(r, 15, 'an', a) for a, p in ANIMAL_PROD.items() if demand(r, 12)[p] == 0) / max(1, sum((g(r, 15, 'an') or {}).values())),
            '卖出均价比(总)': lambda r: sum(v['rel'] * v['q'] for v in r['sales'].values()) / max(1, sum(v['q'] for v in r['sales'].values())),
            '末3天卖出占比': lambda r: sum(v['late_frac'] * v['q'] for v in r['sales'].values()) / max(1, sum(v['q'] for v in r['sales'].values())),
            'd12 现金': lambda r: g(r, 12, 'money'), '终局钱': lambda r: r['final'],
        }
        for nm, fn in feats.items():
            try:
                ds = [fn(a) - fn(b) for a, b in pairs]; ds = [x for x in ds if x == x]
                pos = sum(x > 0 for x in ds); neg = sum(x < 0 for x in ds)
                print('  %-14s 均差 %+9.3f | 前者多 %3d / 少 %3d' % (nm, mean(ds), pos, neg))
            except Exception as e:
                print('  %-14s 错误 %s' % (nm, e))
    top = G.get('top', [])
    byep = collections.defaultdict(list)
    for r in top: byep[r['ep']].append(r)
    W, L = [], []
    for ep, rs in byep.items():
        if len(rs) == 2 and rs[0]['final'] != rs[1]['final']:
            w, l = sorted(rs, key=lambda r: -r['final']); W.append(w); L.append(l)
    pair_diff(W, L, '顶端赢家 − 顶端输家')
    lad = [r for r in R if r['src'] in ('ladder_ours', 'ladder_opp')]
    byep = collections.defaultdict(dict)
    for r in lad: byep[r['ep']][r['src']] = r
    A_, B_ = [], []
    for ep, d in byep.items():
        if 'ladder_ours' in d and 'ladder_opp' in d and d['ladder_ours']['final'] < d['ladder_opp']['final']: A_.append(d['ladder_opp']); B_.append(d['ladder_ours'])
    pair_diff(A_, B_, '赢了我们的天梯对手 − 我方(我方负局)')
