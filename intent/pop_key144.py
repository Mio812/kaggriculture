# -*- coding: utf-8 -*-
# d6 人群状态键(0915):对 corpus_table 全部整带在第 144 步(d6 h0)算放宽键 key2(每格 kind+what, 农夫位置), 附 席位/种子/店序/score/bank。
#   线上对手的农场格子是公开的 ⇒ 用同一函数算对手 d6 键, 同键的带就是对手的合法续带模型(它们 144 步后的动作作用在同样的格子上)。
#   输出 index/pop_key144_0915.json。用法: python intent/pop_key144.py
import os, sys, json, hashlib, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
CT = json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json')); PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def shops_of(r):
    s = r['shops']; return list(s) if isinstance(s, list) else json.loads(s.replace("'", '"'))
def cell2(x):
    if x is None or not isinstance(x, dict) or x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '')
def key2_farm(f):
    h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
    return h([[cell2(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])
out = {}; t0 = time.time()
for i, r in enumerate(CT):
    tid = '%s_s%d' % (r['ep'], int(r['seat'])); p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
    if not os.path.exists(p): continue
    T = json.load(open(p))['tape']; seat = int(r['seat']); g = kagsim.Game(int(r['seed']))
    for t in range(144):
        a = T[t] if t < len(T) else PASS; g.step(*((a, PASS) if seat == 0 else (PASS, a)))
    out[tid] = {'k144': key2_farm(g.observe(seat)['farms'][seat]), 'seat': seat, 'seed': int(r['seed']), 'shops': shops_of(r)[:8], 'score': float(r.get('score') or 0), 'bank': float(r.get('bank') or 0)}
    if i % 2000 == 0: print('  %d/%d %.0fs' % (i, len(CT), time.time() - t0), flush=True)
json.dump(out, open('/mnt/d/kaggle/data/index/pop_key144_0915.json', 'w'))
c = collections.Counter(v['k144'] for v in out.values()); print('带 %d | d6 键簇 %d | 最大簇 %s | ≥20 条的簇 %d(覆盖 %d 条)' % (len(out), len(c), c.most_common(3), sum(1 for k, n in c.items() if n >= 20), sum(n for k, n in c.items() if n >= 20)))
