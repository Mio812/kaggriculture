# -*- coding: utf-8 -*-
# 全局策略①(0915):d6 决策表 = 对每个「前两家店」前缀, 64 条路线对【真实人群】的整局胜率。
#   人群 = corpus_table 的 10,576 条整带(全部来自 ≥2600 分的局), 每条带在它自己的原局种子/店序/席位里重放(FIX_SHOPS 精神: 带只在原语境里有效),
#   我方路线坐另一席 ⇒ 每局唯一的差别就是「对面换成了我们」。前缀内 126-218 个对手 = 未来 6 家店的真实分布样本。评分只认胜负 ⇒ 目标 = 胜率。
#   输出 index/d6_table_0915.json: {'prefix': {'A|B': {rid: [wins, games, mean_margin]}}, 'best': {'A|B': [rid...]}, 'n_opp': {...}}。
#   用法: NPROC=8 [MINSCORE=2600] python intent/d6_table.py
import os, sys, json, time, collections, multiprocessing as mp
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine')
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
NPROC = int(os.environ.get('NPROC', '8')); MINSCORE = float(os.environ.get('MINSCORE', '2600')); MAXOPP = int(os.environ.get('MAXOPP', '400'))
V = json.load(open(os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani_v4.json'))); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
def full_route(rid): return ROUTES[rid] if (rid in NOSW or rid >= 13) else ROUTES[rid][:ES] + ROUTES[ER][ES:]
CT = [r for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json')) if float(r.get('score') or 0) >= MINSCORE and r.get('seed') and r.get('shops')]
def shops_of(r):
    s = r['shops']; return list(s) if isinstance(s, list) else json.loads(s.replace("'", '"'))
by_prefix = collections.defaultdict(list)
for r in CT:
    sh = shops_of(r)
    if len(sh) >= 8: by_prefix['%s|%s' % (sh[0], sh[1])].append(r)
for k in by_prefix: by_prefix[k] = sorted(by_prefix[k], key=lambda r: -float(r.get('score') or 0))[:MAXOPP]
# 人群整带也当候选(0915 E4): d6 状态 = 骨架键(kind+what, 6,375/10,576 条同一状态)且前两家店相同的带, 按 score 取前 POPCAND 条
POPCAND = int(os.environ.get('POPCAND', '40')); PK = json.load(open('/mnt/d/kaggle/data/index/pop_key144_0915.json')) if POPCAND else {}
SKEL = collections.Counter(v['k144'] for v in PK.values()).most_common(1)[0][0] if PK else None
SPLICE = os.environ.get('SPLICE', '0') == '1'      # v3: 人群候选按线上用法评估 = 路线 0 的 d0-d5 前缀 + 该带 144 步起的后缀(v2 整带评估 → 线上拼接 48/70, 自身前缀的库存/种子与我们不同)
K6ONLY = os.environ.get('K6', '0') == '1'          # v3: 只取与路线 0 同 143 步单位动作前缀(k6)的带 = 骨架编排完全相同 ⇒ 拼接最兼容
import hashlib as _hl
def _farm(a): return json.dumps({'f': a.get('farmer') or ['PASS'], 'h': [list(h) for h in (a.get('hands') or [])]}, sort_keys=True)
R0 = full_route(0); K6_R0 = _hl.md5('|'.join(_farm(R0[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
K6_OF = {'%s_s%d' % (r['ep'], int(r['seat'])): r.get('k6') for r in json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))}
cand_by_prefix = {}
for pk in by_prefix:
    a, b = pk.split('|')
    pool = [tid for tid, v in PK.items() if v['k144'] == SKEL and v['shops'][:2] == [a, b] and (not K6ONLY or K6_OF.get(tid) == K6_R0) and os.path.exists('/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid)]
    cand_by_prefix[pk] = sorted(pool, key=lambda t: -PK[t]['score'])[:POPCAND]
print('路线 0 的 k6 = %s, 同 k6 人群带 %d 条 | SPLICE=%s K6=%s' % (K6_R0, sum(1 for t, k in K6_OF.items() if k == K6_R0), SPLICE, K6ONLY), flush=True)
print('路线 %d 人群带 %d(score>=%.0f) 前缀 %d 每前缀对手 %d..%d | 人群候选(骨架键 %s)每前缀 %d..%d' % (len(ROUTES), sum(len(v) for v in by_prefix.values()), MINSCORE, len(by_prefix), min(len(v) for v in by_prefix.values()), max(len(v) for v in by_prefix.values()), (SKEL or '')[:10], min(len(v) for v in cand_by_prefix.values()), max(len(v) for v in cand_by_prefix.values())), flush=True)


def work(prefixes):
    import kglite
    lib, C = kglite.load(); assert lib
    RA = {rid: kglite.encode_tape(full_route(rid), 719, C) for rid in ROUTES}
    out = {}
    for pk in prefixes:
        CA = dict(RA)
        for tid in cand_by_prefix.get(pk, []):
            T = json.load(open('/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid))['tape']
            if len(T) >= 719: CA[tid] = kglite.encode_tape((R0[:144] + T[144:719]) if SPLICE else T, 719, C)
        res = {cid: [0, 0, 0.0] for cid in CA}
        for r in by_prefix[pk]:
            tid = '%s_s%d' % (r['ep'], int(r['seat'])); p = '/mnt/d/kaggle/data/analysis/tapes_all/%s.json' % tid
            if not os.path.exists(p): continue
            T = json.load(open(p))['tape']
            if len(T) < 719: continue
            B = kglite.encode_tape(T, 719, C); seat = int(r['seat']); seed = int(r['seed']); kglite.set_shop_schedule(shops_of(r)[:8])
            for cid, A in CA.items():
                if isinstance(cid, str) and cid.split('_s')[0] == r['ep']: continue           # 候选带不与自己那局的对手/自己对打
                L = kglite.Lite(seed)
                if seat == 1: m0, m1, _ = L.rollout(A, B, 719); mg = m0 - m1
                else: m0, m1, _ = L.rollout(B, A, 719); mg = m1 - m0
                x = res[cid]; x[0] += 1 if mg > 0 else 0; x[1] += 1; x[2] += mg
        kglite.set_shop_schedule([])
        out[pk] = {str(cid): [x[0], x[1], round(x[2] / max(1, x[1]))] for cid, x in res.items()}
        top = sorted(res.items(), key=lambda kv: (-kv[1][0] / max(1, kv[1][1]), -kv[1][2]))[:3]
        print('  %-28s 对手 %3d | 最佳 %s' % (pk, max(x[1] for x in res.values()), [(str(cid)[:14], '%d/%d' % (x[0], x[1]), round(x[2] / max(1, x[1]))) for cid, x in top]), flush=True)
    return out


if __name__ == '__main__':
    t0 = time.time(); keys = sorted(by_prefix); chunks = [keys[i::NPROC] for i in range(NPROC)]
    with mp.Pool(NPROC) as pool: parts = pool.map(work, chunks)
    table = {}
    for p in parts: table.update(p)
    def norm(cid): return int(cid) if cid.isdigit() else cid
    best = {k: [norm(cid) for cid, _ in sorted(v.items(), key=lambda kv: (-kv[1][0] / max(1, kv[1][1]), -kv[1][2]))[:5]] for k, v in table.items()}
    json.dump({'prefix': table, 'best': best, 'n_opp': {k: len(v) for k, v in by_prefix.items()}, 'minscore': MINSCORE, 'popcand': POPCAND, 'skel': SKEL}, open(os.environ.get('D6_OUT', '/mnt/d/kaggle/data/index/d6_table_0915.json'), 'w'))
    TB = V.get('table_v4') or V.get('table') or {}; same = 0; rows = []; n_tape = 0
    for k in sorted(table):
        cur = TB.get(k); b = best[k][0]; wr = lambda cid: table[k][str(cid)][0] / max(1, table[k][str(cid)][1])
        if isinstance(b, str): n_tape += 1
        if cur is not None and str(cur) == str(b): same += 1
        br = max((cid for cid in table[k] if cid.isdigit()), key=lambda cid: (wr(cid), table[k][cid][2]))
        rows.append('%-30s 首选 %-14s(%.0f%%) 最佳路线 %2s(%.0f%%) 旧表 %s(%s)' % (k, str(b)[:14], 100 * wr(b), br, 100 * wr(br), cur, ('%.0f%%' % (100 * wr(str(cur)))) if cur is not None and str(cur) in table[k] else '-'))
    print('\n'.join(rows)); print('首选是人群带的前缀 %d/%d;与旧表一致 %d  done %.0fs' % (n_tape, len(table), same, time.time() - t0))
