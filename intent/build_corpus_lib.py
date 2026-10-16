# -*- coding: utf-8 -*-
# Track 2 v2 装包库(0914):对我方 64 条路线在 216/288/360 步的每个状态键, 从全部语料录带(tape_states 索引)取同键前 N(按 bank)条,
#   存 216 步起的动作后缀 + bank + 店序 + 该带自己的 216/288/360 键(切到它之后还能继续按键再选)。输出 index/corpus_lib_0914.json。
#   用法: N=30 python intent/build_corpus_lib.py
import os, sys, json, collections, time
N = int(os.environ.get('N', '30')); FROM = 216
V = json.load(open(os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani_v4.json'))); SK = V['state_keys']
S = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
EXCL = set()                                                        # 0924: 可选剔除评估池的对局(防录带尺泄漏);默认空 = 老行为
for _d in [x for x in os.environ.get('EXCL_DIRS', '').split(',') if x]:
    import glob as _g
    for _f in _g.glob('/mnt/d/kaggle/data/analysis/%s/*.json' % _d):
        try: EXCL.add(str(json.load(open(_f))['ep']))
        except Exception: pass
def key_of(v, b):
    s = v.get(str(b)); return (s['tiles_nw'] + '|' + s['farmer']) if s else None
by = {b: collections.defaultdict(list) for b in (216, 288, 360)}
for k, v in S.items():
    if k.rsplit('_s', 1)[0] in EXCL: continue
    for b in by:
        kk = key_of(v, b)
        if kk: by[b][kk].append(k)
need = collections.OrderedDict()
for b in by:
    for key in sorted(set(SK[r][str(b)] for r in SK)):
        cands = sorted(by[b].get(key, []), key=lambda k: -(CT.get(k, {}).get('bank') or 0))[:N]
        for k in cands: need.setdefault(k, set()).add(b)
tapes = {}; t0 = time.time(); miss = 0
for k in need:
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % k
    if not os.path.exists(p): miss += 1; continue
    T = json.load(open(p))['tape']
    if len(T) < 719: miss += 1; continue
    r = CT.get(k, {}); v = S[k]
    tapes[k] = {'suffix': T[FROM:], 'from': FROM, 'bank': r.get('bank'), 'name': r.get('name'), 'score': r.get('score'), 'shops': r.get('shops'), 'keys': {str(b): key_of(v, b) for b in (216, 288, 360)}}
by_key = {str(b): {} for b in by}
for b in by:
    for key in set(SK[r][str(b)] for r in SK):
        ids = [k for k in sorted(by[b].get(key, []), key=lambda k: -(CT.get(k, {}).get('bank') or 0))[:N] if k in tapes]
        if ids: by_key[str(b)][key] = ids
out = {'from': FROM, 'n_per_key': N, 'tapes': tapes, 'by_key': by_key, 'source': 'elite corpus tapes_all (>=2600), state-keyed continuations; built 0914'}
OUT = os.environ.get('LIB_OUT', '/mnt/d/kaggle/data/index/corpus_lib_0914.json'); json.dump(out, open(OUT, 'w'))
sz = os.path.getsize(OUT)
print('录带 %d(缺 %d) 键: %s  json %.1f MB [%.0fs]' % (len(tapes), miss, {b: len(by_key[str(b)]) for b in by}, sz / 1e6, time.time() - t0))
