# -*- coding: utf-8 -*-
# d6 人群候选库(0915 E4):把 d6 人群表(d6_table_0915.json)里每个前缀前 TOPK 名的人群带 + 原 216 键续带库(corpus_lib_0915q)全部改成「自第 144 步起的后缀」,
#   附 bank/店序/score 与 216/288/360 的严格状态键(取自 tape_states, 与线上 _j1_key 同源), by_key 沿用。输出 index/corpus_lib_0915d6.json(from=144)。
#   线上: 店序表首选若是带 id(字符串), 在 144 步经 _resolve_pick 换成语料 rid 播放;J1C 再选照旧按键。用法: TOPK=5 python intent/build_corpus_lib_d6.py
import os, json, collections
TOPK = int(os.environ.get('TOPK', '5')); FROM = 144
D = json.load(open('/mnt/d/kaggle/data/index/d6_table_0915.json')); OLD = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0915q.json'))
S = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
def shops_of(r):
    s = r['shops']; return list(s) if isinstance(s, list) else json.loads(s.replace("'", '"'))
def key_of(v, b):
    s = v.get(str(b)); return (s['tiles_nw'] + '|' + s['farmer']) if s else None
need = set(OLD['tapes'].keys()); d6c = collections.defaultdict(list)
for pk, bs in D['best'].items():
    for cid in bs[:TOPK]:
        if isinstance(cid, str): need.add(cid); d6c[pk].append(cid)
tapes = {}; miss = 0
for k in sorted(need):
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % k
    if not os.path.exists(p) or k not in S: miss += 1; continue
    T = json.load(open(p))['tape']
    if len(T) < 719: miss += 1; continue
    r = CT.get(k, {}); v = S[k]; old = OLD['tapes'].get(k) or {}
    tapes[k] = {'suffix': T[FROM:], 'from': FROM, 'bank': old.get('bank') or (float(r.get('bank')) if r.get('bank') else None), 'name': old.get('name') or r.get('name'), 'score': old.get('score') or (float(r.get('score')) if r.get('score') else None),
                'shops': old.get('shops') or (shops_of(r)[:8] if r.get('shops') else None), 'keys': old.get('keys') or {str(b): key_of(v, b) for b in (216, 288, 360)}}
by_key = {b: {key: [t for t in ts if t in tapes] for key, ts in d.items()} for b, d in OLD['by_key'].items()}
for b in by_key:                                                          # 新加入的 d6 带也按它们自己的键登记, 供再选
    for k, t in tapes.items():
        kk = (t['keys'] or {}).get(b)
        if kk and k not in by_key[b].get(kk, []): by_key[b].setdefault(kk, []).append(k)
out = {'from': FROM, 'n_per_key': OLD.get('n_per_key'), 'tapes': tapes, 'by_key': by_key, 'd6_cands': dict(d6c), 'source': (OLD.get('source') or '') + ' | 0915 E4: d6 人群候选(每前缀前 %d 名人群带, 自 144 步起) 并入, from=144' % TOPK}
json.dump(out, open('/mnt/d/kaggle/data/index/corpus_lib_0915d6.json', 'w'))
sz = os.path.getsize('/mnt/d/kaggle/data/index/corpus_lib_0915d6.json') / 1e6
print('lib d6: 带 %d(缺 %d) 其中 d6 候选 %d 条 覆盖前缀 %d/%d | %.1f MB' % (len(tapes), miss, len(set(c for cs in d6c.values() for c in cs)), len(d6c), len(D['best']), sz))
