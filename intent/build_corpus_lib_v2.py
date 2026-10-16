# -*- coding: utf-8 -*-
# 续带库 v2(0915):在 0914 库(按 216/288/360 严键取同键前 N 条, 按 bank)之上补两件今天负局解剖要求的东西:
#   ① 家族先验 fwr:该带所属编排家族(k6)在 ≥2600 人群局里的胜率(2125413c 58.8% / 我们的血统 35.5%), 排序用 (店序前缀匹配, fwr, bank);
#   ② 畜群/项目多样性配额:每个键先各保 Q 条「牛≥9 / 羊≥11 / 鹅≥3 / 番茄≥8」类(按 fwr, bank), 再按 fwr, bank 填满 N ——
#      20 负局里 8 局中差负局全是「畜群配比 vs 店序倾向」, 库里没有相应变体就选不到。
#   输出 index/corpus_lib_0915v2.json(from=216)。用法: N=200 Q=12 python intent/build_corpus_lib_v2.py
import os, sys, json, collections, time
N = int(os.environ.get('N', '200')); Q = int(os.environ.get('Q', '12')); FROM = 216; MINSCORE = float(os.environ.get('MINSCORE', '2600'))
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); SK = V['state_keys']
S = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
def key_of(v, b):
    s = v.get(str(b)); return (s['tiles_nw'] + '|' + s['farmer']) if s else None
def jd(x):
    return x if isinstance(x, dict) else json.loads(str(x).replace("'", '"'))
fam = collections.defaultdict(lambda: [0, 0])
for k, r in CT.items():
    f = fam[r.get('k6')]; f[1] += 1; f[0] += 1 if str(r.get('won')) in ('1', 'True', 'true') else 0
FWR = {f: (w / n if n >= 20 else 0.45) for f, (w, n) in fam.items()}                       # 小家族给中性先验
def herd_cls(r):
    a = jd(r.get('anim') or {}); p = jd(r.get('plants') or {}); out = []
    if a.get('COW', 0) >= 9: out.append('cow9')
    if a.get('SHEEP', 0) >= 11: out.append('sheep11')
    if a.get('GOOSE', 0) >= 3: out.append('goose3')
    if p.get('TOMATO', 0) >= 8: out.append('tomato8')
    return out
by = {b: collections.defaultdict(list) for b in (216, 288, 360)}
for k, v in S.items():
    if k not in CT or float(CT[k].get('score') or 0) < MINSCORE: continue
    for b in by:
        kk = key_of(v, b)
        if kk: by[b][kk].append(k)
def rank_key(k):
    r = CT[k]; return (-FWR.get(r.get('k6'), 0.45), -float(r.get('bank') or 0))
need = collections.OrderedDict(); by_key = {str(b): {} for b in by}; quota_hits = collections.Counter()
for b in by:
    for key in sorted(set(SK[r][str(b)] for r in SK)):
        pool = sorted(by[b].get(key, []), key=rank_key); chosen = []; seen = set()
        for cls in ('cow9', 'sheep11', 'goose3', 'tomato8'):
            got = 0
            for k in pool:
                if got >= Q: break
                if k in seen or cls not in herd_cls(CT[k]): continue
                chosen.append(k); seen.add(k); got += 1; quota_hits[cls] += 1
        for k in pool:
            if len(chosen) >= N: break
            if k not in seen: chosen.append(k); seen.add(k)
        if chosen: by_key[str(b)][key] = chosen
        for k in chosen: need.setdefault(k, set()).add(b)
tapes = {}; t0 = time.time(); miss = 0
for k in need:
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % k
    if not os.path.exists(p): miss += 1; continue
    T = json.load(open(p))['tape']
    if len(T) < 719: miss += 1; continue
    r = CT[k]; v = S[k]; sh = jd(r.get('shops') or [])
    tapes[k] = {'suffix': T[FROM:], 'from': FROM, 'bank': float(r.get('bank') or 0), 'name': r.get('name'), 'score': float(r.get('score') or 0), 'shops': list(sh)[:8] if isinstance(sh, list) else None,
                'keys': {str(b): key_of(v, b) for b in (216, 288, 360)}, 'fwr': round(FWR.get(r.get('k6'), 0.45), 3), 'herd': herd_cls(r)}
by_key = {b: {key: [k for k in ks if k in tapes] for key, ks in d.items()} for b, d in by_key.items()}
out = {'from': FROM, 'n_per_key': N, 'tapes': tapes, 'by_key': by_key, 'source': 'elite corpus tapes_all (>=2600), state-keyed continuations; v2 0915: family win-rate prior (fwr) + herd/tomato quotas Q=%d per key' % Q}
json.dump(out, open('/mnt/d/kaggle/data/index/corpus_lib_0915v2.json', 'w'))
sz = os.path.getsize('/mnt/d/kaggle/data/index/corpus_lib_0915v2.json')
print('库 v2: 带 %d(缺 %d) 键: %s | 配额命中 %s | fwr 分位 %s | %.1f MB [%.0fs]' % (len(tapes), miss, {b: len(by_key[b]) for b in by_key}, dict(quota_hits), sorted(t['fwr'] for t in tapes.values())[::max(1, len(tapes) // 4)], sz / 1e6, time.time() - t0))
