# -*- coding: utf-8 -*-
# 把活对手池里的【主干血统整局录带】收成候选路线(按 d6 前两店配对), 供「按店序选最强变体」验证:
#   血统判定 = 1..143 步农场动作与路线 0 前缀完全相同(店序表在 144 才分叉);输出 routes_tetsutani_tapes.json(基 13 + 番茄 3 + 录带路线 ≥20, noswitch 标记)与候选表。
import os, sys, json, glob, hashlib
R = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_tom.json')); ROUTES = {int(k): v for k, v in R['routes'].items()}
def farm(a): return json.dumps({'f': a.get('farmer') or ['PASS'], 'h': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)
pre0 = [farm(ROUTES[0][t]) for t in range(1, 144)]
AN = '/mnt/d/kaggle/data/analysis'
files = []
for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine,ladder_opp_tapes_high,ladder_opp_tapes_top100,ladder_opp_tapes_elite').split(','):
    files += sorted(glob.glob(AN + '/' + d + '/*.json'))
nid = max(ROUTES) + 1; out = dict(R['routes']); cands = {}; seen = set(); rows = []
for f in files:
    try: P = json.load(open(f))
    except Exception: continue
    T = P.get('tape') or []
    if len(T) < 719: continue
    key = hashlib.md5(json.dumps(T).encode()).hexdigest()[:10]
    if key in seen: continue
    seen.add(key)
    same = sum(1 for t in range(1, 144) if farm(T[t]) == pre0[t - 1])
    if same < 140: continue                                            # 非血统前缀
    raw = list(P.get('shops') or [])
    shops = [x[1] if isinstance(x, (list, tuple)) else x for x in raw][:2]      # [[day, shop], ...] 或 [shop, ...]
    if len(shops) < 2:                                                          # 精英池文件没存店序 ⇒ 从日包回放 step144 观测取
        rp = glob.glob('/mnt/d/kaggle/data/daily/%s.json' % P.get('ep')) + glob.glob('/mnt/d/kaggle/data/daily/*/%s.json' % P.get('ep'))
        if not rp: continue
        try:
            st = json.load(open(rp[0]))['steps']; ob = st[144][int(P.get('seat', 0))].get('observation') or {}
            shops = list((ob.get('town') or {}).get('unlocked_shops') or [])[:2]
        except Exception:
            continue
        if len(shops) < 2: continue
    # 与该店序的表路线在 144-647 的相同率
    base = R['table'].get('|'.join(shops), 0); RT = ROUTES[int(base)]
    same_mid = sum(1 for t in range(144, 648) if farm(T[t]) == farm(RT[t]))
    out[str(nid)] = T
    meta = {'id': nid, 'ep': str(P.get('ep')), 'name': P.get('name'), 'shops': shops, 'bank': P.get('bank'), 'opp_bank': P.get('opp_bank'), 'won': P.get('won'), 'same_mid': same_mid, 'src': os.path.basename(os.path.dirname(f))}
    cands.setdefault('|'.join(shops), []).append(meta); rows.append(meta); nid += 1
R2 = dict(R); R2['routes'] = out; R2['tape_cands'] = cands; R2['noswitch'] = [int(k) for k in out if int(k) >= 13]
json.dump(R2, open('/mnt/d/kaggle/data/index/routes_tetsutani_tapes.json', 'w'))
print('扫描 %d 文件, 血统整局录带 %d 条, 覆盖店序组合 %d' % (len(files), len(rows), len(cands)))
for k, v in sorted(cands.items(), key=lambda kv: -len(kv[1])):
    print('  %-32s %d 条: %s' % (k, len(v), ' '.join('%d(%s,%s,mid%d,%.0fk)' % (m['id'], m['ep'][-6:], (m['name'] or '')[:8], m['same_mid'], (m['bank'] or 0) / 1000) for m in v)))
