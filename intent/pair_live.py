# -*- coding: utf-8 -*-
# 0925: 两个 record_live_pool 目录(同网格同对手, 记录是对手视角)逐局配对:我方胜率、只 A 赢 / 只 B 赢、McNemar z、钱差配对, 以及 B 的镜像锁动作分布与分组胜率
#   用法: python intent/pair_live.py <dirA> <dirB>
import sys, json, glob, math, collections, statistics as st
def load(d):
    out = {}
    for f in glob.glob(d.rstrip('/') + '/*.json'):
        r = json.load(open(f)); sh = '|'.join((x[1] if isinstance(x, (list, tuple)) else str(x)) for x in (r.get('shops') or []))   # 录带池店序可能是 [天, 店] 对
        out[(r['seed'], r['seat'], sh, r.get('pool_ep', ''))] = r        # 录带池: 同一种子表对每条带重复 ⇒ 键必须含 pool_ep
    return out
A, B = load(sys.argv[1]), load(sys.argv[2]); ks = sorted(set(A) & set(B))
mg = lambda r: r['opp_bank'] - r['bank']
wa = lambda r: 1 if mg(r) > 0.5 else 0                                  # 0926 更正: 只有严格多钱才算我方胜(原 1 − won 把平局算成胜)
sc = lambda r: 1.0 if mg(r) > 0.5 else (0.5 if abs(mg(r)) <= 0.5 else 0.0)
oa = sum(1 for k in ks if wa(A[k]) and not wa(B[k])); ob = sum(1 for k in ks if wa(B[k]) and not wa(A[k]))
d = [mg(B[k]) - mg(A[k]) for k in ks]
print('%s vs %s: %d 局 | A 胜 %d (%.1f%%) · B 胜 %d (%.1f%%) | 只A %d / 只B %d, z %+.2f | 钱差配对 %+.0f ± %.0f' % (
    sys.argv[1].rstrip('/').split('/')[-1], sys.argv[2].rstrip('/').split('/')[-1], len(ks), sum(wa(A[k]) for k in ks), 100 * sum(wa(A[k]) for k in ks) / max(1, len(ks)),
    sum(wa(B[k]) for k in ks), 100 * sum(wa(B[k]) for k in ks) / max(1, len(ks)), oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob)), st.mean(d) if d else 0, (st.stdev(d) / math.sqrt(len(d))) if len(d) > 1 else 0))
_t = [sum(1 for k in ks if abs(mg(X[k])) <= 0.5) for X in (A, B)]
if any(_t):                                                             # 有平局时另报得分口径配对(胜 1 / 平 0.5 / 负 0);放在主结果行之后(闸门脚本取 head -1)
    _d = [sc(B[k]) - sc(A[k]) for k in ks]; _se = (st.stdev(_d) / math.sqrt(len(_d))) if len(_d) > 1 else 0
    print('  [得分口径] A 平 %d · B 平 %d | A 得分 %.1f · B 得分 %.1f | 配对得分差 %+.3f ± %.3f /局, z %+.2f' % (
        _t[0], _t[1], sum(sc(A[k]) for k in ks), sum(sc(B[k]) for k in ks), st.mean(_d) if _d else 0, _se, (st.mean(_d) / _se) if _se else 0))
grp = collections.defaultdict(list)
for k in ks:
    ml = B[k].get('our_mlock') or []
    grp[' / '.join('%s:%s' % (x['step'], x['act']) for x in ml) or 'none'].append(k)
for g, K in sorted(grp.items(), key=lambda kv: -len(kv[1])):
    leads = [x['lead'] for k in K for x in (B[k].get('our_mlock') or []) if x['step'] == 144]
    print('  B 锁动作 %-26s %3d 局: A 胜 %d · B 胜 %d | 144 步钱差 %s' % (g, len(K), sum(wa(A[k]) for k in K), sum(wa(B[k]) for k in K),
          ('中位 %+.0f [%+.0f, %+.0f]' % (st.median(leads), min(leads), max(leads))) if leads else '-'))
