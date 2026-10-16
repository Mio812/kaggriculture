# -*- coding: utf-8 -*-
# 真人群锦标赛图(0917 夜, USER「用图理论」): 节点 = 开局族(d0 卖麦件数档 × d1-d5 身体类), 边 = 官方日包里两族真实交手的胜率;
#   与实验室图(meta_matrix / panel)对照: 实验室里 Q5 打 Q70 99%, 真人群里是否如此;各族在人群里的份额(按对局数)→ 面板权重的实证来源;族 BT 评分 = 野外适应度序。
#   数据: index/ep_features/<ep>.json(strong_screen 的缓存, 每局两席 sig05/money)。用法: [MIN_N=15] python intent/pop_graph.py
import os, json, glob, re, collections, math, itertools
FEAT = '/mnt/d/kaggle/data/index/ep_features'; MIN_N = int(os.environ.get('MIN_N', '15'))


def d0_wheat(sig):
    m = re.search(r'WH(\d+)', sig.split('|')[0]); return int(m.group(1)) if m else 0


def body(sig):
    days = sig.split('|')
    fe = sum(1 for d in days[1:6] if re.search(r'FE\d', d)); wh_big = any(int(x) > 12 for d in days[1:6] for x in re.findall(r'WH(\d+)', d))
    eg = any('EG' in d for d in days[1:6])
    return 'v4x' if fe >= 4 and not wh_big else ('egg' if eg else 'other')


def node(sig):
    q = d0_wheat(sig); b = body(sig)
    if b != 'v4x': return b
    if q == 0: return 'v4x|Q0'
    if q < 5: return 'v4x|Q1-4'
    if q < 10: return 'v4x|Q5-9'
    if q < 20: return 'v4x|Q10-19'
    if q < 40: return 'v4x|Q20-39'
    if q < 50: return 'v4x|Q40-49'
    if q < 60: return 'v4x|Q50-59'
    if q < 70: return 'v4x|Q60-69'
    if q < 80: return 'v4x|Q70-79'
    return 'v4x|Q80+'


share = collections.Counter(); E = collections.Counter(); N = collections.Counter(); money = collections.defaultdict(list); nep = 0
for f in glob.glob(FEAT + '/*.json'):
    try: J = json.load(open(f))
    except Exception: continue
    S = J.get('seats') or []
    if len(S) != 2 or S[0].get('money') is None or S[1].get('money') is None: continue
    a, b = node(S[0]['sig05']), node(S[1]['sig05']); nep += 1
    share[a] += 1; share[b] += 1; money[a].append(S[0]['money']); money[b].append(S[1]['money'])
    if a == b: continue
    w = 1 if S[0]['money'] > S[1]['money'] else 0
    E[(a, b)] += w; N[(a, b)] += 1; E[(b, a)] += 1 - w; N[(b, a)] += 1
nodes = [t for t, c in share.most_common() if c >= 2 * MIN_N]
print('真人群图: %d 局 %d 席;节点(族)按席位份额:' % (nep, sum(share.values())))
for t in nodes: print('  %-12s %5.1f%%  均钱 %6.0f' % (t, 100 * share[t] / sum(share.values()), sum(money[t]) / len(money[t])))


def wr(a, b):
    n = N[(a, b)]; return (E[(a, b)] / n, n) if n >= MIN_N else None


print('\n邻接表(行胜列 %%, 局数 ≥ %d 才显示;· = 样本不足)' % MIN_N)
print('%-12s' % '' + ''.join('%9s' % t.replace('v4x|', '')[:8] for t in nodes))
for a in nodes:
    print('%-12s' % a + ''.join('%9s' % ('—' if a == b else ('·' if wr(a, b) is None else '%3.0f%%/%d' % (100 * wr(a, b)[0], wr(a, b)[1]))) for b in nodes))
# BT(MM)
p = {t: 1.0 for t in nodes}
for _ in range(2000):
    q = {}
    for a in nodes:
        W = sum(E[(a, b)] for b in nodes if b != a) + 0.5; s = sum((N[(a, b)] + 1) / (p[a] + p[b]) for b in nodes if b != a)
        q[a] = W / s if s else 1.0
    g = math.exp(sum(math.log(v) for v in q.values()) / len(q)); p = {k: v / g for k, v in q.items()}
print('\n族 BT 评分(400·log10, 真交手局):')
for t in sorted(nodes, key=lambda t: -p[t]): print('  %-12s %+6.0f  (份额 %.1f%%)' % (t, 400 * math.log10(p[t]), 100 * share[t] / sum(share.values())))
cyc = [(a, b, c) for a, b, c in itertools.combinations(nodes, 3) if wr(a, b) and wr(b, c) and wr(c, a) and wr(a, b)[0] > .5 and wr(b, c)[0] > .5 and wr(c, a)[0] > .5]
cyc += [(a, c, b) for a, b, c in itertools.combinations(nodes, 3) if wr(a, c) and wr(c, b) and wr(b, a) and wr(a, c)[0] > .5 and wr(c, b)[0] > .5 and wr(b, a)[0] > .5]
print('\n三元环(真人群) %d 个: %s' % (len(cyc), '; '.join('%s>%s>%s' % (a.replace('v4x|', ''), b.replace('v4x|', ''), c.replace('v4x|', '')) for a, b, c in cyc[:12])))
