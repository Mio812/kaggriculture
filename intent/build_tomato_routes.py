# -*- coding: utf-8 -*-
# 番茄项目变体路线(0914):对手(血统)在 d18(step 432)起多种 10 格番茄、d26-29 每天多卖 20 番茄(披萨/农贸店多时值 +12~18k)。
#   做法 = 纯选择:把这些天梯对手带的 step≥432 段接到我方同前缀路线上(先验证 0-431 农场动作与表路线逐步相同), 生成 routes_tetsutani_tom.json(routes + table + tom 映射)。
import os, sys, json, glob
R = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani.json')); ROUTES = {int(k): v for k, v in R['routes'].items()}
TABLE = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
AN = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine'
CANDS = {'108709918': 0, '108716203': 0, '108710944': 1, '108645495': None}      # ep -> 预期基路线(None = 由店序查表)
def farm(a): return json.dumps({'f': a.get('farmer') or ['PASS'], 'h': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)
out_routes = dict(R['routes']); tom = {}; nid = max(ROUTES) + 1; info = []
for ep, base in CANDS.items():
    pf = glob.glob(AN + '/%s_s*.json' % ep)
    if not pf: print(ep, '无带'); continue
    P = json.load(open(pf[0])); T = P['tape']
    rp = '/mnt/d/kaggle/data/ladder_56214157/%s.json' % ep
    if not os.path.exists(rp): rp = '/mnt/d/kaggle/data/ladder_56212936/%s.json' % ep
    j = json.load(open(rp)); st = j['steps']; sp = int(P['seat'])
    shops144 = tuple(st[144][sp]['observation']['town']['unlocked_shops'][:2]); r = TABLE.get(shops144, 0) if base is None else base
    RT = ROUTES[r]
    diffs = [t for t in range(719) if farm(T[t]) != farm(RT[t])]
    first = diffs[0] if diffs else None; pre = sum(1 for t in diffs if t < 432); post = sum(1 for t in diffs if t >= 432)
    shops_all = st[min(700, len(st) - 1)][sp]['observation']['town']['unlocked_shops']
    money432 = st[432][sp]['observation']['farms'][sp]['money']
    tom_sold = sum(int(m[2]) for t in range(432, 719) for m in ((st[t + 1][sp].get('action') or {}).get('market') or []) if m and len(m) > 2 and m[0] == 'SELL' and m[1] == 'TOMATO' and int(m[2]) < 500)
    info.append((ep, r, first, pre, post, shops_all, money432, tom_sold, P['bank']))
    print('ep %s 基路线 %d 首个农场动作差异 step %s(432 前差异 %d, 后 %d) 店序 %s 对手 d18 钱 %.0f 番茄卖 %d 终局 %.0f' % (ep, r, first, pre, post, '/'.join(s[:5] for s in shops_all), money432, tom_sold, P['bank']))
    if pre <= int(os.environ.get('TOM_PRE_MAX', '20')) and post > 0 and tom_sold >= 50 and base is not None:
        var = list(RT[:432]) + [dict(T[t]) for t in range(432, 719)]
        out_routes[str(nid)] = var; tom.setdefault(str(r), []).append({'id': nid, 'ep': ep, 'shops': shops_all, 'pizza_farmers': sum(1 for s in shops_all[:6] if s in ('PIZZA_SHOP', 'FARMERS_MARKET'))}); nid += 1
R2 = dict(R); R2['routes'] = out_routes; R2['tom'] = tom; R2['tom_step'] = 432
R2['source'] = R.get('source', '') + ' | tomato-project variants spliced at step 432 from ladder opponent tapes (public replays) 0914'
json.dump(R2, open('/mnt/d/kaggle/data/index/routes_tetsutani_tom.json', 'w'))
print('tom map:', tom)
