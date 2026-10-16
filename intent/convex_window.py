# -*- coding: utf-8 -*-
# 0926 凸价窗口缺口核实(USER 批准「1 和 2 并行」):
#   每局用 kagsim_tel2 按原种子/原店序重放双方真实动作(steps[t+1].action), 逐步取双方逐品类成交件数与收入(遥测差分)⇒ 单步实际均价;
#   「窗口成交」= 单步实际均价 ≥ 2 × 基础价(胡萝卜 35 / 番茄 60 / 蛋 50;其余品类同口径作参照)。
#   组: h26 天梯 2200+ 局(我方 vs 对手)· 09-25 官方日包顶端局(双方 ~2900+)。
#   用法: python intent/convex_window.py [顶端局数=60]
import sys, os, json, glob, csv, collections, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
NTOP = int(sys.argv[1]) if len(sys.argv) > 1 else 60
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; MY = {'Z-A', 'MioValentine'}
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
BASE = {'WHEAT': 25, 'CARROT': 35, 'TOMATO': 60, 'STRAWBERRY': 120, 'MELON': 250, 'EGG': 50, 'MILK': 160, 'WOOL': 200, 'FERTILIZER': 100}
def run(J):
    ST = J['steps']; info = J.get('info') or {}
    seed = info.get('seed') or (J.get('configuration') or {}).get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed))
    prev = [g.telemetry(0), g.telemetry(1)]
    out = [collections.defaultdict(float) for _ in (0, 1)]; opp_steps = collections.Counter()
    for t in range(719):
        pr = g.observe(0)['market']['prices']
        for it in ('CARROT', 'TOMATO', 'EGG'):
            if float(pr.get(it, 0)) >= 2 * BASE[it]: opp_steps[it] += 1
        g.step(acts[0][t], acts[1][t])
        cur = [g.telemetry(0), g.telemetry(1)]
        for s in (0, 1):
            for it in P:
                du = cur[s]['sold_by_item'][it] - prev[s]['sold_by_item'][it]
                if du <= 0: continue
                dr = cur[s]['sell_rev_by_item'][it] - prev[s]['sell_rev_by_item'][it]
                out[s]['rev_' + it] += dr; out[s]['n_' + it] += du
                if dr / du >= 2 * BASE[it]: out[s]['win_rev_' + it] += dr; out[s]['win_n_' + it] += du
        prev = cur
    fin = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    for s in (0, 1): out[s]['money'] = fin[s]['money']; out[s]['won'] = fin[s]['money'] > fin[1 - s]['money']
    return out, opp_steps
groups = collections.defaultdict(list); opps = collections.defaultdict(list)
for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_56554227/1*.json')):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []
    mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: continue
    o, os_ = run(J); groups['h26'].append(o[mine[0]]); groups['h26对手'].append(o[1 - mine[0]]); opps['h26局'].append(os_)
man = list(csv.DictReader(open('/mnt/d/kaggle/data/daily/manifests/m_2026-09-25.csv', encoding='utf-8')))[:NTOP]
for r in man:
    fp = '/mnt/d/kaggle/data/daily/%s.json' % r['episode_id']
    if not os.path.exists(fp): continue
    try:
        J = json.load(open(fp)); o, os_ = run(J)
        groups['顶端'] += [o[0], o[1]]; opps['顶端局'].append(os_)
    except Exception as e:
        print('skip', r['episode_id'], repr(e)[:60])
print('局数: h26 %d · 顶端 %d 局(%d 席位)' % (len(groups['h26']), len(opps['顶端局']), len(groups['顶端'])))
for nm, L in opps.items():
    print('%s 每局价格处在窗口(≥2×基础价)的步数中位: ' % nm + ' · '.join('%s %d' % (it, st.median([x[it] for x in L])) for it in ('CARROT', 'TOMATO', 'EGG')))
print('\n%-12s %s' % ('每席位中位', '  '.join('%22s' % g for g in ('h26', 'h26对手', '顶端'))))
for it in P:
    cells = []
    for gname in ('h26', 'h26对手', '顶端'):
        L = groups[gname]
        tot = st.median([x['rev_' + it] for x in L]) if L else 0; win = st.median([x['win_rev_' + it] for x in L]) if L else 0
        share = (sum(x['win_rev_' + it] for x in L) / max(1, sum(x['rev_' + it] for x in L))) if L else 0
        cells.append('%7.0f 窗 %6.0f (%3.0f%%)' % (tot, win, 100 * share))
    print('%-12s %s' % (it, '  '.join('%22s' % c for c in cells)))
print('终局钱中位: ' + ' · '.join('%s %.0f' % (g, st.median([x['money'] for x in groups[g]])) for g in ('h26', 'h26对手', '顶端')))
