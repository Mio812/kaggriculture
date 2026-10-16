# -*- coding: utf-8 -*-
# 对手侧状态键续带库(0918, USER「能不能找到融合的更强的方法」): 把 tape_states 16,100 席位里【人群高频键】的真实整局带(216 步起后缀)并入语料库,
#   在线用对手的观测农田(tiles+farmer 全可见)算键 → 同键人群带 = rollout 的对手模型(代替「自家 64 条路线里最近邻」);带标 opp=1, 不进我方候选。
#   elite 池对手覆盖(排除评估池 ep 后): d9 189/284 同键可匹配, top200 键就有 151/284。
#   用法: BASE=index/corpus_lib_0917.json OUT=index/corpus_lib_0918opp.json [TOPK=216:200,288:100,360:50] [N=3] [EXCL=1] [SRC=index|elite] python intent/build_opp_lib.py
#     SRC=elite: 人群 = elite 池本身(神谕库, 对手模型 = 本尊带, 只用来验证机制上限, ⛔ 不能提交);SRC=index(默认): tape_states 全库, EXCL=1 排除评估池 ep(无泄漏)。
import os, json, glob, collections, time
IDX = '/mnt/d/kaggle/data/index'; AN = '/mnt/d/kaggle/data/analysis'
BASE = os.environ.get('BASE', IDX + '/corpus_lib_0917.json'); OUT = os.environ.get('OUT', IDX + '/corpus_lib_0918opp.json')
TOPK = {int(a): int(b) for a, b in (x.split(':') for x in os.environ.get('TOPK', '216:200,288:100,360:50').split(','))}
N = int(os.environ.get('N', '3')); EXCL = os.environ.get('EXCL', '1') == '1'; SRC = os.environ.get('SRC', 'index'); FROM = 216
t0 = time.time()
L = json.load(open(BASE)); tapes = L['tapes']; by_key = L['by_key']
S = json.load(open(IDX + '/tape_states.json'))
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open(IDX + '/corpus_table_0914.json'))}
def key_of(v, b):
    s = v.get(str(b)); return (s['tiles_nw'] + '|' + s['farmer']) if s else None
excl = set()
if EXCL and SRC == 'index':
    for d in ('ladder_opp_tapes_elite', 'elite_hold', 'ladder_opp_tapes_mine', 'ladder_opp_tapes_high', 'ladder_opp_tapes_ourband'):
        for f in glob.glob(AN + '/%s/*.json' % d):
            try: excl.add(str(json.load(open(f))['ep']))
            except Exception: pass
if SRC == 'elite':
    pool = {}
    for f in glob.glob(AN + '/ladder_opp_tapes_elite/*.json'):
        r = json.load(open(f)); pool['%s_s%d' % (r['ep'], int(r['seat']))] = r
    universe = {k: S[k] for k in pool if k in S}
else:
    universe = {k: v for k, v in S.items() if k.split('_s')[0] not in excl}
by = {b: collections.defaultdict(list) for b in TOPK}
for k, v in universe.items():
    for b in by:
        kk = key_of(v, b)
        if kk: by[b][kk].append(k)
need = collections.OrderedDict()
for b, topk in TOPK.items():
    freq = sorted(by[b].items(), key=lambda kv: -len(kv[1]))
    for kk, ks in (freq if SRC == 'elite' else freq[:topk]):
        pick = sorted(ks, key=lambda k: -(CT.get(k, {}).get('bank') or 0))[:N]
        for k in pick: need.setdefault(k, set()).add(b)
added = 0; miss = 0
for k in need:
    if k in tapes: tapes[k]['opp'] = tapes[k].get('opp', 0); continue      # 已在我方语料里的带保持可作我方候选
    if SRC == 'elite': T = pool[k]['tape']
    else:
        p = AN + '/tapes_all/%s.json' % k
        if not os.path.exists(p): miss += 1; continue
        T = json.load(open(p))['tape']
    if len(T) < 719: miss += 1; continue
    r = CT.get(k, {}); v = S[k]
    tapes[k] = {'suffix': T[FROM:], 'from': FROM, 'bank': r.get('bank'), 'name': r.get('name'), 'score': r.get('score'), 'shops': r.get('shops') or (pool[k].get('shops') if SRC == 'elite' else None),
                'keys': {str(b): key_of(v, b) for b in (216, 288, 360)}, 'opp': 1}
    added += 1
# by_key: 加入对手侧键(只列本库里有的带)
for b in TOPK:
    d = by_key.setdefault(str(b), {})
    for kk, ks in by[b].items():
        ids = [k for k in sorted(ks, key=lambda k: -(CT.get(k, {}).get('bank') or 0)) if k in tapes][:N]
        if ids and kk not in d: d[kk] = ids
L['tapes'] = tapes; L['by_key'] = by_key; L['source'] = (L.get('source') or '') + ' + opp keys 0918 (SRC=%s EXCL=%s TOPK=%s N=%d)' % (SRC, EXCL, TOPK, N)
json.dump(L, open(OUT, 'w'))
print('base %d 带 → %d 带(新增对手侧 %d, 缺 %d);by_key 键数 %s;排除 ep %d;json %.1f MB [%.0fs] → %s' % (len(L['tapes']) - added, len(tapes), added, miss, {b: len(by_key[str(b)]) for b in TOPK}, len(excl), os.path.getsize(OUT) / 1e6, time.time() - t0, OUT))
