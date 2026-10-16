# -*- coding: utf-8 -*-
# 对手识别①(0915):为 64 条路线 + 语料库 862 条带建「净供给签名」= 各检查步之前的累计市场净卖出(SELL − BUY_PRODUCT, 按 9 种产品)。
#   线上把观测到的市场库存减去「只有我方动作」的单侧模拟库存, 得到对手的累计净供给, 与签名求最近邻 ⇒ 对手模型不再是固定 3 条表路线。
#   输出 index/opp_sig_0915.json: {'ckpts': [...], 'items': [...], 'routes': {rid: {ckpt: [9]}}, 'corpus': {tid: {ckpt: [9]}}}
import os, json, collections
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
CKPTS = [48, 72, 96, 120, 144, 168, 192, 216, 252, 288, 324, 360, 432, 504]
V = json.load(open(os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani_v4.json'))); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
LIB = json.load(open('/mnt/d/kaggle/data/index/corpus_lib_0914.json'))


def signature(tape):
    cum = [0] * 9; out = {}; nxt = 0
    for t in range(720):
        while nxt < len(CKPTS) and CKPTS[nxt] == t: out[str(t)] = list(cum); nxt += 1
        if t >= len(tape): continue
        for m in (tape[t].get('market') or []):
            if not m or len(m) < 3: continue
            try: n = int(m[2])
            except Exception: continue
            if m[1] not in ITEMS: continue
            i = ITEMS.index(m[1])
            if m[0] == 'SELL': cum[i] += n
            elif m[0] == 'BUY_PRODUCT': cum[i] -= n
    return out


sig = {'ckpts': CKPTS, 'items': ITEMS, 'routes': {}, 'corpus': {}}
for rid in sorted(ROUTES):
    T = ROUTES[rid] if (rid in NOSW or rid >= 13) else ROUTES[rid][:ES] + ROUTES[ER][ES:]
    sig['routes'][str(rid)] = signature(T)
miss = 0
for tid in LIB['tapes']:
    p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
    if not os.path.exists(p): miss += 1; continue
    sig['corpus'][tid] = signature(json.load(open(p))['tape'])
json.dump(sig, open(os.environ.get('SIG_OUT', '/mnt/d/kaggle/data/index/opp_sig_0915.json'), 'w'))
print('签名: 路线 %d 语料 %d(缺 %d) 检查步 %s' % (len(sig['routes']), len(sig['corpus']), miss, CKPTS))
# 区分度: 144 步时路线两两 L1 距离分布
import itertools
d = [sum(abs(a - b) for a, b in zip(sig['routes'][x]['144'], sig['routes'][y]['144'])) for x, y in itertools.combinations(sorted(sig['routes']), 2)]
d.sort(); print('144 步路线两两 L1 距离 分位 10/50/90:', d[len(d) // 10], d[len(d) // 2], d[9 * len(d) // 10], '| 相同签名的对数:', sum(1 for x in d if x == 0), '/', len(d))
