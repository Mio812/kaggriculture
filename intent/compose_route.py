# -*- coding: utf-8 -*-
# 补丁合成(0914):基路线 + 若干补丁(index/patches/<ep>.json 的 farm 差异, 可限定天数区间)⇒ 合成路线;冲突(同步同单位)按补丁顺序优先, 报冲突数。
#   市场单 = 基路线自己的(额外产出靠 VT7_DEAD_STOCK 壳变现)。用法: python intent/compose_route.py <out_routes.json> <base_id> <patch_spec>[,<patch_spec>...]
#   patch_spec = ep[:d_from-d_to]  例如 108753427:21-29,108709918:18-29
import os, sys, json, copy
R = json.load(open(os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani_v2.json')))
ROUTES = {int(k): v for k, v in R['routes'].items()}
out_path = sys.argv[1]; base = int(sys.argv[2]); specs = sys.argv[3].split(',')
def units(a): return [list(a.get('farmer') or ['PASS'])] + [list(h) for h in (a.get('hands') or [])]
def rebuild(a, us): return {'farmer': us[0], 'hands': us[1:], 'market': [list(m) for m in (a.get('market') or [])]}
new = copy.deepcopy(ROUTES[base]); owner = {}; conflicts = 0; applied = 0; buys = 0
for spec in specs:
    ep, rng = (spec.split(':') + ['0-29'])[:2]; d0, d1 = [int(x) for x in rng.split('-')]
    P = json.load(open('/mnt/d/kaggle/data/index/patches/%s.json' % ep))
    assert int(P['base']) == base, 'patch base %s != %d' % (P['base'], base)
    for d in P['farm']:
        t = d['t']
        if not (d0 <= t // 24 <= d1): continue
        key = (t, d['u'])
        if key in owner and owner[key] != ep: conflicts += 1; continue
        us = units(new[t])
        while len(us) <= d['u']: us.append(['PASS'])
        us[d['u']] = list(d['new']) if d['new'] else ['PASS']
        new[t] = rebuild(new[t], us); owner[key] = ep; applied += 1
    # 补丁需要的采购单(BUY_SEED/BUY_ANIMAL/BUY_LAND/BUY_PRODUCT)从来源录带并入(同步同类同品不重复)
    for d in P['market']:
        t = d['t']
        if not (d0 <= t // 24 <= d1): continue
        import collections as _c
        key = lambda m: (str(m[0]), m[1] if len(m) > 1 else None)
        NEED = ('HIRE', 'BUY_LAND', 'BUY_SEED', 'BUY_ANIMAL')            # 补丁自身需要的采购;麦采购仍照基路线, 肥采购(施肥补丁的耗材)按 MERGE_FERT 并入
        MERGE_FERT = os.environ.get('MERGE_FERT', '1') == '1'
        need = lambda m: m and (str(m[0]) in NEED or (MERGE_FERT and str(m[0]) == 'BUY_PRODUCT' and len(m) > 1 and m[1] == 'FERTILIZER'))
        cb = _c.Counter(key(m) for m in new[t]['market'] if need(m))
        cn = _c.Counter(key(m) for m in d['new'] if need(m))
        for m in d['new']:
            k = key(m) if m else None
            if need(m) and cn[k] > cb[k] and len(new[t]['market']) < 10:
                new[t]['market'].append(list(m)); cb[k] += 1; buys += 1
nid = max(ROUTES) + 1
R2 = dict(R); R2['routes'] = dict(R['routes']); R2['routes'][str(nid)] = new
R2['noswitch'] = sorted(set(int(x) for x in (R.get('noswitch') or [])) | {nid})
R2.setdefault('composed', {})[str(nid)] = {'base': base, 'patches': specs}
json.dump(R2, open(out_path, 'w'))
print('合成路线 %d = 基 %d + %s: 应用 %d 步·单位, 并入采购单 %d, 冲突 %d → %s' % (nid, base, specs, applied, buys, conflicts, out_path))
