# -*- coding: utf-8 -*-
# 语料续带质量筛(0915):8 负局里 2 局输在续带本身的缺陷(喂 269 次/常规 367;仓满丢弃 37 件)。对语料库每条整带在它自己的店序下单侧重放(kagsim),
#   统计 逃畜次数(相邻两天畜数下降)、丢弃件数(telemetry discarded)、被拒买单、终局钱;输出 index/corpus_quality_0915.json 并给出剔除名单(逃畜>0 或丢弃>10)。
#   用法: python intent/corpus_quality.py
import os, sys, json, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CT = {'%s_s%d' % (r['ep'], int(r['seat'])): r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
def shops_of(r):
    s = r['shops']; return list(s) if isinstance(s, list) else json.loads(s.replace("'", '"'))
out = {}; t0 = time.time(); exact = 0
for i, (tid, meta) in enumerate(LIB['tapes'].items()):
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
    if not os.path.exists(p): continue
    T = json.load(open(p))['tape']; r = CT.get(tid) or {}
    ep, st_ = tid.split('_s'); pp = '/mnt/d/kaggle/data/analysis/tapes_all/%s_s%d.json' % (ep, 1 - int(st_))
    OT = json.load(open(pp))['tape'] if os.path.exists(pp) else None; exact += 1 if OT else 0   # 对手席也在库 ⇒ 双带精确重放(席 1 带在 PASS 对手下杂草抽签会漂)
    seed = int(r.get('seed') or 1000003); shops = shops_of(r)[:8] if r.get('shops') else (meta.get('shops') or [])
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); seat = int(tid.split('_s')[1]); animals = []; escapes = 0
    for t in range(719):
        if t % 24 == 0:
            f = g.observe(seat)['farms'][seat]; n = sum(1 for row in f['tiles'] for c in row if isinstance(c, dict) and c.get('animal'))
            if animals and n < animals[-1] and t // 24 < 27: escapes += animals[-1] - n   # d27 前的逃畜才算缺陷(终局停喂是合法省饲)
            animals.append(n)
        a = T[t] if t < len(T) else PASS
        b = (OT[t] if (OT and t < len(OT)) else PASS)
        g.step(*((a, b) if seat == 0 else (b, a)))
    kagsim.set_shop_schedule([]); tel = g.telemetry(seat); f = g.observe(seat)['farms'][seat]
    disc = sum(int(v) for v in (tel.get('discarded_by_item') or tel.get('discarded') or {}).values()) if isinstance(tel.get('discarded_by_item') or tel.get('discarded'), dict) else int(tel.get('discarded', 0) or 0)
    out[tid] = {'escapes': escapes, 'discarded': disc, 'money_solo': round(f['money']), 'animals_max': max(animals) if animals else 0, 'animals_end': animals[-1] if animals else 0, 'bank': meta.get('bank'), 'score': meta.get('score')}
    if i % 100 == 0: print('  %d/%d %.0fs' % (i, len(LIB['tapes']), time.time() - t0), flush=True)
json.dump(out, open('/mnt/d/kaggle/data/index/corpus_quality_0915.json', 'w'))
bad = [k for k, v in out.items() if v['escapes'] > 0 or v['discarded'] > 10]
print('精确重放(对手席在库) %d | 带 %d | 逃畜>0: %d | 丢弃>10: %d | 剔除 %d | 单机钱 分位 10/50/90: %s' % (exact, len(out), sum(1 for v in out.values() if v['escapes'] > 0), sum(1 for v in out.values() if v['discarded'] > 10), len(bad), [sorted(v['money_solo'] for v in out.values())[int(q * len(out))] for q in (.1, .5, .9)]))
print('样例 bad:', [(k, out[k]['escapes'], out[k]['discarded']) for k in bad[:8]])
