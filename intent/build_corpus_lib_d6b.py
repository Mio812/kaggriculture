# -*- coding: utf-8 -*-
# d6 分支语料库 v2(0920, USER「再多融合一下」):我方 d6 农田键 = 人群主键 8ce01e427b(7,913 席位, ≥2850 分的 5,587 个:Mengfei Li 801 / feel the agi 664 / keiz 417 /
#   Artem 399 / Unknown Mother-Goose 379 / Jesse Bullard 352)⇒ 顶端反应式身体的 d6→d29 整局(番茄项目/照料/卖单节拍)对我们是状态兼容的续带 = 「赢家进库」。
#   与 0915 E4(表选, build_corpus_lib_d6.py)的区别: 按 rollout 再选(J1C_STEPS 含 144), 按队伍分选带, 排除评估池 ep。库格式同 corpus_lib, from=144(全部带后缀从 144 起), by_key 加 '144' 层。
#   用法: BASE=index/corpus_lib_0917.json OUT=index/corpus_lib_0920_d6.json [MINSCORE=2850] [N=400] [PERTEAM=40] python intent/build_corpus_lib_d6b.py
import os, json, glob, collections, time
IDX = '/mnt/d/kaggle/data/index'; AN = '/mnt/d/kaggle/data/analysis'
BASE = os.environ.get('BASE', IDX + '/corpus_lib_0917.json'); OUT = os.environ.get('OUT', IDX + '/corpus_lib_0920_d6.json')
MINSCORE = float(os.environ.get('MINSCORE', '2850')); N = int(os.environ.get('N', '400')); PERTEAM = int(os.environ.get('PERTEAM', '40')); FROM = 144
t0 = time.time()
L = json.load(open(BASE)); S = json.load(open(IDX + '/tape_states.json'))
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open(IDX + '/corpus_table_0914.json'))}
def key_of(v, b):
    s = v.get(str(b)); return (s['tiles_nw'] + '|' + s['farmer']) if s else None
excl = set()
for d in ('ladder_opp_tapes_elite', 'elite_hold', 'ladder_opp_tapes_mine', 'ladder_opp_tapes_high', 'ladder_opp_tapes_ourband') + tuple(x for x in os.environ.get('EXCL_DIRS', '').split(',') if x):   # 0924: 可追加剔除
    for f in glob.glob(AN + '/%s/*.json' % d):
        try: excl.add(str(json.load(open(f))['ep']))
        except Exception: pass
by6 = collections.defaultdict(list)
for k, v in S.items():
    if k.split('_s')[0] in excl: continue
    r = CT.get(k)
    if not r or (r.get('score') or 0) < MINSCORE: continue
    kk = key_of(v, 144)
    if kk: by6[kk].append((-(r.get('score') or 0), -(r.get('bank') or 0), k))
pick6 = {}
for kk, lst in by6.items():
    if len(lst) < 20: continue
    lst.sort(); per = collections.Counter(); ids = []
    for _, _, k in lst:
        nm = (CT.get(k) or {}).get('name') or '?'
        if per[nm] >= PERTEAM: continue
        per[nm] += 1; ids.append(k)
        if len(ids) >= N: break
    pick6[kk] = ids
big = max(pick6, key=lambda k: len(by6[k])) if pick6 else None
print('d6 键(≥20 席位, score≥%.0f): %d 个;最大键 %s → 人群 %d 席位, 选 %d 带' % (MINSCORE, len(pick6), (big or '')[:12], len(by6[big]) if big else 0, len(pick6[big]) if big else 0))
need = set(L['tapes'].keys()) | {k for ids in pick6.values() for k in ids}
tapes = {}; miss = 0
for k in need:
    p = AN + '/tapes_all/%s.json' % k
    if not os.path.exists(p): miss += 1; continue
    T = json.load(open(p))['tape']
    if len(T) < 719: miss += 1; continue
    r = CT.get(k, {}); v = S.get(k, {}); old = L['tapes'].get(k, {})
    tapes[k] = {'suffix': T[FROM:], 'from': FROM, 'bank': r.get('bank', old.get('bank')), 'name': r.get('name', old.get('name')), 'score': r.get('score', old.get('score')), 'shops': r.get('shops', old.get('shops')),
                'fwr': old.get('fwr'), 'keys': ({str(b): key_of(v, b) for b in (144, 216, 288, 360)} if v else old.get('keys', {})), 'opp': old.get('opp', 0), 'd6': int(k not in L['tapes'])}
by_key = {b: dict(d) for b, d in L['by_key'].items()}; by_key['144'] = {}
for kk, ids in pick6.items(): by_key['144'][kk] = [k for k in ids if k in tapes]
for b in ('216', '288', '360'): by_key[b] = {kk: [k for k in ids if k in tapes] for kk, ids in by_key[b].items()}
out = {'from': FROM, 'n_per_key': L.get('n_per_key'), 'tapes': tapes, 'by_key': by_key, 'source': (L.get('source') or '') + ' + d6 branch v2 0920 (top bodies score>=%.0f, N=%d/key, perteam %d, eval pools excluded)' % (MINSCORE, N, PERTEAM)}
json.dump(out, open(OUT, 'w'))
nd6 = sum(1 for t in tapes.values() if t['d6'])
print('带 %d(旧 %d + d6 新 %d, 缺 %d);144 层键 %d(主键 %d 带);json %.1f MB [%.0fs] → %s' % (len(tapes), len(tapes) - nd6, nd6, miss, len(by_key['144']), max(len(v) for v in by_key['144'].values()) if by_key['144'] else 0, os.path.getsize(OUT) / 1e6, time.time() - t0, OUT))
