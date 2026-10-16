# -*- coding: utf-8 -*-
# 放宽状态键 key2(0915):每格只取 (kind, 作物/畜/建筑) + 农夫位置(h0 时恒为仓格), 不看 planted_day/yield/施肥/照料计数;
#   严键在 8 负局里 3 局 216 步起零候选(现金闸/壳改了库存与种植日), 放宽后由 rollout 判续带可行性。
#   对 64 条路线与语料库 862 条带用 kagsim 单侧重放(对手 PASS)算 216/288/360 的 key2 → index/key2_0915.json。线上用 _j1_key2(obs) 同函数。
import os, sys, json, hashlib, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json')); PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; B = (216, 288, 360)


def cell2(x):
    if x is None or not isinstance(x, dict): return None
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '')


def key2(obs):
    f = obs['farms'][int(obs.get('player', 0))]; h = lambda x: hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]
    return h([[cell2(x) for x in row] for row in f['tiles']]) + '|' + h(f['farmer'])


def keys_of(tape, seed=1000003):
    g = kagsim.Game(seed); out = {}
    for t in range(max(B) + 1):
        if t in B: out[str(t)] = key2(g.observe(0))
        g.step(tape[t] if t < len(tape) else PASS, PASS)
    return out


t0 = time.time(); K = {'routes': {}, 'corpus': {}}
for rid in sorted(ROUTES):
    T = ROUTES[rid] if (rid in NOSW or rid >= 13) else ROUTES[rid][:ES] + ROUTES[ER][ES:]
    K['routes'][str(rid)] = keys_of(T)
for i, tid in enumerate(LIB['tapes']):
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
    if not os.path.exists(p): continue
    K['corpus'][tid] = keys_of(json.load(open(p))['tape'])
json.dump(K, open('/mnt/d/kaggle/data/index/key2_0915.json', 'w'))
import collections
for b in B:
    c = collections.Counter(list(K['routes'][r][str(b)] for r in K['routes']) + [K['corpus'][t][str(b)] for t in K['corpus']])
    print('step %d: key2 不同 %d 个(严键: 路线 %d 个); 最大簇 %s' % (b, len(c), len(set((V['state_keys'][r] or {}).get(str(b)) for r in V['state_keys'])), c.most_common(2)))
print('done %.0fs 路线 %d 语料 %d' % (time.time() - t0, len(K['routes']), len(K['corpus'])))
