# -*- coding: utf-8 -*-
# 0914 精英语料压缩表:tapes_all(≥2600 分录带)每条 → 家族键(1-143 步农场动作 md5)/ d9 / d12 键 / 店序(名字列表)/ 钱 / 种植数(按作物, 含按旬)/ 买畜(含按旬)/ 买地日 / 施肥 / 喂 / PASS / 卖单件数(按品, 含按旬)/ 开局麦单型
#   一次扫描落盘 index/corpus_table_0914.json, 之后的「天花板分解」分析都在表上跑, 不再解析 1.4 GB。
import json, glob, hashlib, collections, sys
def farm(a): return json.dumps({'f': a.get('farmer') or ['PASS'], 'h': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)
rows = []
for f in sorted(glob.glob('/mnt/d/kaggle/data/analysis/tapes_all/*.json')):
    try: P = json.load(open(f))
    except Exception: continue
    T = P.get('tape') or []
    if len(T) < 719: continue
    k6 = hashlib.md5('|'.join(farm(T[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
    k9 = hashlib.md5('|'.join(farm(T[t]) for t in range(1, 216)).encode()).hexdigest()[:8]
    k12 = hashlib.md5('|'.join(farm(T[t]) for t in range(1, 288)).encode()).hexdigest()[:8]
    pdec = collections.defaultdict(lambda: [0, 0, 0]); sdec = collections.defaultdict(lambda: [0, 0, 0]); adec = collections.defaultdict(lambda: [0, 0, 0])
    plants = collections.Counter(); anim = collections.Counter(); land = []; fert = harv = feed = water = passes = 0; sells = collections.Counter(); buyw = buyf = 0; hires = 0
    for t, a in enumerate(T):
        dec = min(2, t // 240)
        for m in (a.get('market') or []):
            if not m: continue
            if m[0] == 'BUY_LAND': land.append(t // 24)
            elif m[0] == 'HIRE': hires += 1
            elif m[0] == 'BUY_ANIMAL' and len(m) > 2: anim[m[1]] += int(m[2]); adec[m[1]][dec] += int(m[2])
            elif m[0] == 'BUY_PRODUCT' and len(m) > 2:
                if m[1] == 'WHEAT': buyw += int(m[2])
                if m[1] == 'FERTILIZER': buyf += int(m[2])
            elif m[0] == 'SELL' and len(m) > 2 and int(m[2]) < 500: sells[m[1]] += int(m[2]); sdec[m[1]][dec] += int(m[2])
        for u in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
            if not u: continue
            op = u[0]
            if op == 'PLANT' and len(u) > 1: plants[u[1]] += 1; pdec[u[1]][dec] += 1
            elif op == 'HARVEST': harv += 1
            elif op == 'FERTILIZE': fert += 1
            elif op == 'FEED': feed += 1
            elif op == 'WATER': water += 1
            elif op == 'PASS': passes += 1
    m0 = [tuple(m) for m in (T[0].get('market') or []) if m and m[0] in ('BUY_PRODUCT', 'SELL') and len(m) > 2 and m[1] == 'WHEAT']
    opening = ' '.join(('B' if m[0] == 'BUY_PRODUCT' else 'S') + str(m[2]) for m in m0) or '-'
    shops = [(x[1] if isinstance(x, (list, tuple)) else x) for x in (P.get('shops') or [])]
    rows.append({'ep': P.get('ep'), 'seat': P.get('seat'), 'name': P.get('name'), 'score': P.get('min_score'), 'bank': P.get('bank'), 'opp_bank': P.get('opp_bank'), 'won': P.get('won'), 'day': str(P.get('day'))[:10], 'seed': P.get('seed'),
                 'shops': shops, 'k6': k6, 'k9': k9, 'k12': k12, 'plants': dict(plants), 'anim': dict(anim), 'land': land, 'fert': fert, 'harv': harv, 'feed': feed, 'water': water, 'passes': passes, 'sells': dict(sells), 'buyw': buyw, 'buyf': buyf, 'hires': hires, 'opening': opening,
                 'pdec': {k: v for k, v in pdec.items()}, 'sdec': {k: v for k, v in sdec.items()}, 'adec': {k: v for k, v in adec.items()}})
json.dump(rows, open('/mnt/d/kaggle/data/index/corpus_table_0914.json', 'w'))
print('rows', len(rows), 'with pdec', sum(1 for r in rows if r['pdec']))
