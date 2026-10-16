# -*- coding: utf-8 -*-
# 补丁提取(0914 "吸收强者的长处"):对手血统录带 vs 同基路线 ⇒ 农场动作差异 (step, unit, ours, theirs) + 市场单差异, 按天/动作类型汇总, 存 index/patches/<ep>.json。
#   用法: python intent/extract_patch.py <pool_tape.json> <base_route_id> [ROUTES_FILE]
import os, sys, json, collections
rf = sys.argv[3] if len(sys.argv) > 3 else '/mnt/d/kaggle/data/index/routes_tetsutani.json'
R = json.load(open(rf)); ROUTES = {int(k): v for k, v in R['routes'].items()}
P = json.load(open(sys.argv[1])); T = P['tape']; base = int(sys.argv[2]); B = ROUTES[base]
ep = os.path.basename(sys.argv[1]).split('_')[0]
def units(a): return [list(a.get('farmer') or ['PASS'])] + [list(h) for h in (a.get('hands') or [])]
farm_diff = []; mkt_diff = []
for t in range(719):
    u0 = units(B[t]); u1 = units(T[t]); n = max(len(u0), len(u1))
    for i in range(n):
        a0 = u0[i] if i < len(u0) else None; a1 = u1[i] if i < len(u1) else None
        if a0 != a1: farm_diff.append({'t': t, 'u': i, 'base': a0, 'new': a1})
    m0 = [list(m) for m in (B[t].get('market') or [])]; m1 = [list(m) for m in (T[t].get('market') or [])]
    if m0 != m1: mkt_diff.append({'t': t, 'base': m0, 'new': m1})
by_day = collections.defaultdict(lambda: collections.Counter())
for d in farm_diff:
    k = (d['new'] or ['PASS'])[0] if d['new'] else 'NONE'
    by_day[d['t'] // 24][k] += 1
print('ep %s vs 路线 %d: 农场动作差异 %d 步·单位, 市场单差异 %d 步' % (ep, base, len(farm_diff), len(mkt_diff)))
for day in sorted(by_day):
    print('  d%2d: %s' % (day, ' '.join('%s%d' % (k[:5], v) for k, v in by_day[day].most_common(8))))
os.makedirs('/mnt/d/kaggle/data/index/patches', exist_ok=True)
json.dump({'ep': ep, 'base': base, 'shops': P.get('shops'), 'bank': P.get('bank'), 'farm': farm_diff, 'market': mkt_diff}, open('/mnt/d/kaggle/data/index/patches/%s.json' % ep, 'w'))
