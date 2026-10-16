# -*- coding: utf-8 -*-
# 验证天梯对局是不是镜像局:对手 d6 农场键是否 = 人群主干 8ce01e;对手录带与 vT7 店序表路线逐步相同率;对手卖单是否带「提前一步/SELL 先」外壳。
#   用法: ROUTES_FILE=.. python intent/mirror_check_eps.py <replay.json> [...]
import os, sys, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import tape_states as TS
K144 = '8ce01e427b/ec858a3b58'
R = json.load(open(os.environ['ROUTES_FILE'])); ROUTES = {int(k): v for k, v in R['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
AN = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine'
def norm(a):
    return json.dumps({'farmer': a.get('farmer') or ['PASS'], 'hands': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)
for path in sys.argv[1:]:
    j = json.load(open(path)); st = j['steps']; ep = os.path.basename(path)[:-5]
    pool = glob.glob(AN + '/%s_s*.json' % ep)
    if not pool: print(ep, '无对手带'); continue
    P = json.load(open(pool[0])); os_ = int(P['seat']); T = P['tape']
    ob = st[144][os_].get('observation') or {}
    k = TS.farm_state(ob, os_) if ob.get('farms') else None
    key = (k['tiles_nw'] + '/' + k['farmer']) if k else '?'
    shops = tuple(list((ob.get('town') or {}).get('unlocked_shops') or [])[:2])
    r = TABLE.get(shops, 0); RT = ROUTES[r]
    same = sum(1 for t in range(144, 648) if norm(T[t]) == norm(RT[t])); same_all = sum(1 for t in range(0, 719) if norm(T[t]) == norm(RT[t]))
    # 外壳指纹:① SELL 排在 BUY 前的步数占比(step>=144 且同一步既有 SELL 又有 BUY);② 对手在 t 卖的品在路线 t+1..t+3 才卖(提前)
    both = [t for t in range(144, 719) if any(m and m[0] == 'SELL' for m in (T[t].get('market') or [])) and any(m and str(m[0]).startswith('BUY') for m in (T[t].get('market') or []))]
    sf = sum(1 for t in both if next((str(m[0]) for m in (T[t]['market'] or []) if m), '') == 'SELL')
    lead = 0; tot = 0
    for t in range(144, 716):
        for m in (T[t].get('market') or []):
            if m and len(m) > 1 and m[0] == 'SELL' and m[1] not in ('WHEAT', 'FERTILIZER'):
                tot += 1
                if not any(x and len(x) > 1 and x[0] == 'SELL' and x[1] == m[1] for x in (RT[t].get('market') or [])) and any(x and len(x) > 1 and x[0] == 'SELL' and x[1] == m[1] for u in range(t + 1, t + 4) for x in (RT[u].get('market') or [])):
                    lead += 1
    print('ep %s 对手席 %d 键 %s %s | 店序 %s ⇒ 表路线 %d | 农场动作同路线: 144-647 %d/504, 全局 %d/719 | 同步 SELL+BUY 步 %d 中 SELL 在前 %d | 卖单比路线提前 %d/%d(%.0f%%) | 对手钱 %.0f 我 %.0f' % (
        ep, os_, key, '=主干' if key == K144 else '≠主干', '/'.join(shops), r, same, same_all, len(both), sf, lead, tot, 100.0 * lead / max(1, tot), P['bank'], P['opp_bank']))
