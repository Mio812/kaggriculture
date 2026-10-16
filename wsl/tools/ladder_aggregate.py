# 跨局汇总(分析流水线第 3 步): python ladder_aggregate.py SUB
# 读 /mnt/d/kaggle/data/ladder_SUB/rows.json(采集元数据)+ /mnt/d/kaggle/data/analysis/SUB/*.json(replay_exact --json)
# 产出 /mnt/d/kaggle/data/analysis/SUB/aggregate_YYYYMMDD.md + .json:
#   覆盖率 X/Y(有逐位重放的局 / 采集到的局)· 按对手分段的 W-L 与钱 · 「对−我」按品类 / 按 4 天段 / 按动作 / 动物欠账 / 夜丢 / 走步,
#   每项给 均值、出现局数(差距超阈值)、出处(局 id);再按输局子集重算;末尾列「重复出现的差距 Top 8」(⛔不写原因, 只写差距与出处)
import sys, os, json, glob, time, statistics, collections
SUB = sys.argv[1]
LAD = '/mnt/d/kaggle/data/ladder_%s' % SUB; ANA = '/mnt/d/kaggle/data/analysis/%s' % SUB
rows = json.load(open(LAD + '/rows.json')) if os.path.exists(LAD + '/rows.json') else []
meta = {int(r['ep']): r for r in rows}
games = []
for fp in sorted(glob.glob(ANA + '/*.json')):
    if os.path.basename(fp).startswith('aggregate'): continue
    try: g = json.load(open(fp))
    except Exception: continue
    if 'seats' in g: games.append(g)
ITEMS = ['STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'FERTILIZER', 'WHEAT', 'CARROT', 'TOMATO']
ACTS = ['WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'FERTILIZE', 'PICKUP', 'DROP', 'DIG', 'PLACE', 'BUILD_PASTURE', 'BUILD_COOP']
def band(score):
    if score is None: return '?'
    return '<1000' if score < 1000 else ('1000-1400' if score < 1400 else ('1400-1800' if score < 1800 else ('1800-2200' if score < 2200 else '2200+')))
def stat(vals, thr):
    vals = [v for v in vals if v is not None]
    if not vals: return None
    return {'mean': sum(vals) / len(vals), 'median': statistics.median(vals), 'n': len(vals), 'n_over': sum(1 for v in vals if v > thr), 'n_under': sum(1 for v in vals if v < -thr)}
def gaps(subset):
    out = {'items': {}, 'by4': {}, 'acts': {}, 'other': {}, 'prov': collections.defaultdict(list)}
    for it in ITEMS:
        d = [(g['seats']['opp']['sold'].get(it, 0) - g['seats']['me']['sold'].get(it, 0), g['episode']) for g in subset]
        out['items'][it] = stat([x[0] for x in d], 20)
        for v, e in d:
            if abs(v) > 20: out['prov']['item:' + it].append('%s%+d' % (e, v))
    for b in range(8):
        for it in ITEMS:
            d = [g['seats']['opp']['sold_by4'].get(str(b), {}).get(it, 0) - g['seats']['me']['sold_by4'].get(str(b), {}).get(it, 0) for g in subset]
            st = stat(d, 10)
            if st and (abs(st['mean']) >= 5):
                key = 'd%d-%d:%s' % (b * 4, b * 4 + 3, it); out['by4'][key] = st
                for v, g in zip(d, subset):
                    if abs(v) > 10: out['prov']['seg:' + key].append('%s%+d' % (g['episode'], v))
    for a in ACTS:
        d = [g['seats']['opp']['acts'].get(a, 0) - g['seats']['me']['acts'].get(a, 0) for g in subset]
        out['acts'][a] = stat(d, 30)
    for k, f in (('moves', lambda s: s['moves']), ('passes', lambda s: s['passes']), ('lost_night', lambda s: s['lost_night']), ('unfed', lambda s: s['animals'].get('未喂', 0)), ('uncared', lambda s: s['animals'].get('未照料', 0)),
                 ('wheat_harvests', lambda s: s['wheat_harvests']), ('wheat_mean', lambda s: s['wheat_mean']), ('sell_revenue', lambda s: s['telemetry']['sell_revenue']), ('total_spend', lambda s: s['telemetry']['total_spend']),
                 ('hire_paid', lambda s: s['telemetry']['hire_paid']), ('sold_units', lambda s: s['telemetry']['sold_units']), ('discarded', lambda s: s['telemetry']['shed_discarded_units'])):
        d = [f(g['seats']['opp']) - f(g['seats']['me']) for g in subset]
        out['other'][k] = stat(d, 0)
    # 钱差首次 >3k 的日
    fd = []
    for g in subset:
        mm, mo = g['seats']['me']['money_day'], g['seats']['opp']['money_day']
        fd.append(next((d for d in range(min(len(mm), len(mo))) if mo[d] - mm[d] > 3000), None))
    out['other']['first_gap_day'] = stat([x for x in fd if x is not None], 0)
    return out
def main():
    n_all = len(rows); n_exact = sum(1 for g in games if g.get('exact')); n_games = len(games)
    lines = ['# 分析汇总 sub %s — %s' % (SUB, time.strftime('%Y-%m-%d %H:%M')), '',
             '- 覆盖率: 采集 %d 局, 已下载并逐位重放 %d 局(逐位一致 %d)⇒ **%d/%d**' % (n_all, n_games, n_exact, n_exact, n_all)]
    W = sum(1 for r in rows if (r.get('my_reward') or 0) > (r.get('opp_reward') or 0)); L = sum(1 for r in rows if (r.get('my_reward') or 0) < (r.get('opp_reward') or 0))
    lines.append('- 全部采集局 W-L %d-%d;我方钱 均 %.0f 中位 %.0f;对手钱 均 %.0f' % (W, L, statistics.mean([r['my_reward'] or 0 for r in rows]) if rows else 0, statistics.median([r['my_reward'] or 0 for r in rows]) if rows else 0, statistics.mean([r['opp_reward'] or 0 for r in rows]) if rows else 0))
    byb = collections.defaultdict(list)
    for r in rows: byb[band(r.get('opp_score'))].append(r)
    lines.append('- 按对手分段: ' + ' | '.join('%s: %d 局 W%d 我 %.0f 对 %.0f' % (b, len(v), sum(1 for r in v if (r.get('my_reward') or 0) > (r.get('opp_reward') or 0)), statistics.mean([r['my_reward'] or 0 for r in v]), statistics.mean([r['opp_reward'] or 0 for r in v])) for b, v in sorted(byb.items())))
    subsets = [('全部重放局', games), ('输局', [g for g in games if g['final']['opp'] > g['final']['me']]), ('对手 ≥1000 分', [g for g in games if (meta.get(int(g['episode']), {}).get('opp_score') or 0) >= 1000])]
    agg = {'coverage': {'collected': n_all, 'replayed': n_games, 'exact': n_exact}, 'subsets': {}}
    for name, sub in subsets:
        if not sub: lines.append('\n## %s: 0 局' % name); continue
        G = gaps(sub); agg['subsets'][name] = {k: v for k, v in G.items() if k != 'prov'}
        lines.append('\n## %s(%d 局)「对−我」' % (name, len(sub)))
        lines.append('- 品类件数: ' + '  '.join('%s %+.0f(超20件 %d/%d局)' % (it[:5], G['items'][it]['mean'], G['items'][it]['n_over'], G['items'][it]['n']) for it in ITEMS if G['items'][it] and (abs(G['items'][it]['mean']) >= 5)))
        lines.append('- 4 天段×品类(|均差|≥5): ' + '  '.join('%s %+.0f' % (k, v['mean']) for k, v in sorted(G['by4'].items(), key=lambda kv: -abs(kv[1]['mean']))[:12]))
        lines.append('- 动作: ' + '  '.join('%s %+.0f' % (a[:6], G['acts'][a]['mean']) for a in ACTS if G['acts'][a] and abs(G['acts'][a]['mean']) >= 10))
        lines.append('- 其他(对−我): ' + '  '.join('%s %+.0f' % (k, v['mean']) for k, v in G['other'].items() if v))
        top = sorted([(abs(v['mean']) * v['n'], 'item:' + it, v) for it, v in G['items'].items() if v] + [(abs(v['mean']) * v['n'] * 3, 'seg:' + k, v) for k, v in G['by4'].items()], key=lambda x: -x[0])[:8]
        lines.append('- **重复出现的差距 Top 8**(差距 · 局数 · 出处):')
        for _, k, v in top:
            prov = G['prov'].get(k, [])
            lines.append('  - %s: 均 %+.0f, %d/%d 局超阈值; 出处 %s' % (k, v['mean'], (v['n_over'] + v['n_under']), v['n'], ' '.join(prov[:6])))
    lines.append('\n⛔本表只写差距与出处,不写原因;候选原因进 hypotheses.json,由 verify_hypothesis.py 在固定店配对尺子上复现金额后才升级为「突破点」。')
    os.makedirs(ANA, exist_ok=True)
    tag = time.strftime('%Y%m%d')
    open(ANA + '/aggregate_%s.md' % tag, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    json.dump(agg, open(ANA + '/aggregate_%s.json' % tag, 'w'), ensure_ascii=False, indent=1)
    print('\n'.join(lines))
    print('\n-> %s/aggregate_%s.md' % (ANA, tag))
if __name__ == '__main__':
    main()
