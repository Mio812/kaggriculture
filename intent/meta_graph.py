# -*- coding: utf-8 -*-
# 人群博弈图分析(0917 夜, USER「用图理论」): 节点 = 策略(公开血统各版本 + 我方各版), 有向加权边 = 配对活打胜率(meta_matrix.json + analysis/panel_* 池)。
#   输出: ①邻接表 ②Condorcet 判定 + 三元环(石头剪刀布)清单 ③Bradley-Terry 评分(终评 = 锁定后两周对局的 BT 重打, 这是同一估计量)
#        ④候选对若干人群情景的期望胜率(现人群权重 / 全 V46 / 全最新 fork / 均匀), 说明「选哪一版 + 选哪个 Q」不随情景翻转才算稳。
#   用法: [CANDS=h6c,h6a,h5o40,h5,h3b8] [SCEN=index/panel_weights.json] python intent/meta_graph.py
import os, json, glob, math, itertools
AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
CANDS = [c for c in os.environ.get('CANDS', 'h6c,h6a,h5o40,h5,h3b8').split(',') if c]
PUB = ['v43', 'v44', 'pipe4', 'v45', 'pipe7', 'pipe8', 'v46', 'v47', 'v48', 'k0006', 'v44y4']
OWN_OLD = ['h2', 'h3b8', 't6b', 'j1cp', 't5cw']
E = {}   # (a, b) -> (a_wins, n)


def add(a, b, w, n):
    if n <= 0: return
    if (a, b) in E: w0, n0 = E[(a, b)]; E[(a, b)] = (w0 + w, n0 + n)
    else: E[(a, b)] = (w, n)


# 1) 公开节点两两(meta_matrix.py 填的)
mm = json.load(open(IDX + '/meta_matrix.json')) if os.path.exists(IDX + '/meta_matrix.json') else {}
for k, st in mm.items():
    a, b = k.split('>'); add(a, b, st['a_wins'], st['n'])
# 2) 我方候选对面板(panel_<opp>_<pkg>)
for d in glob.glob(AN + '/panel_*'):
    parts = os.path.basename(d).split('_')
    if len(parts) != 3: continue
    _, opp, pkg = parts
    if pkg not in CANDS: continue
    fs = glob.glob(d + '/*.json')
    if not fs: continue
    r = [json.load(open(f)) for f in fs]; add(pkg, opp, sum(1 for x in r if not x['won']), len(r))
nodes = sorted({x for e in E for x in e}, key=lambda t: (t not in CANDS, t in OWN_OLD, t))


def wr(a, b):
    """a 对 b 的胜率(两向合并), 无边返回 None"""
    w = n = 0
    if (a, b) in E: w += E[(a, b)][0]; n += E[(a, b)][1]
    if (b, a) in E: w += E[(b, a)][1] - E[(b, a)][0]; n += E[(b, a)][1]
    return (w / n, n) if n else None


# ① 邻接表
print('==== 人群博弈图: %d 节点 %d 条有向边(行 = 该节点对列节点的胜率%%, 括号局数; · = 未打)' % (len(nodes), len(E)))
print('%-7s' % '' + ''.join('%7s' % t[:6] for t in nodes))
for a in nodes:
    row = []
    for b in nodes:
        if a == b: row.append('%7s' % '—'); continue
        x = wr(a, b); row.append('%7s' % '·' if x is None else '%6.0f%%' % (100 * x[0]))
    print('%-7s' % a + ''.join(row))

# ② Condorcet 与三元环
print('\n==== Condorcet(对每个已交手节点都 >50%)与石头剪刀布环')
for a in nodes:
    xs = [(b, wr(a, b)) for b in nodes if b != a and wr(a, b)]
    if xs and all(x[0] > 0.5 for _, x in xs): print('  Condorcet 赢家: %s(%d 个对手全 >50%%, 最低 %.1f%% vs %s)' % (a, len(xs), 100 * min(x[0] for _, x in xs), min(xs, key=lambda t: t[1][0])[0]))
cyc = []
for a, b, c in itertools.combinations(nodes, 3):
    ab, bc, ca = wr(a, b), wr(b, c), wr(c, a)
    if not (ab and bc and ca): continue
    if ab[0] > 0.5 and bc[0] > 0.5 and ca[0] > 0.5: cyc.append((a, b, c, ab[0], bc[0], ca[0]))
    ba, cb, ac = 1 - ab[0], 1 - bc[0], 1 - ca[0]
    if ba > 0.5 and cb > 0.5 and ac > 0.5: cyc.append((a, c, b, ac, cb, ba))
print('  三元环 %d 个:' % len(cyc))
for a, b, c, x, y, z in cyc[:20]: print('    %s →%.0f%%→ %s →%.0f%%→ %s →%.0f%%→ %s' % (a, 100 * x, b, 100 * y, c, 100 * z, a))

# ③ Bradley-Terry(MM 迭代, 每向加 0.5 局先验防无穷)
p = {t: 1.0 for t in nodes}
W = {t: 0.0 for t in nodes}; N = {}
for (a, b), (w, n) in E.items():
    W[a] += w + 0.5; W[b] += n - w + 0.5; N[(a, b)] = N.get((a, b), 0) + n + 1; N[(b, a)] = N.get((b, a), 0) + n + 1
for _ in range(2000):
    q = {}
    for a in nodes:
        s = sum(N[(a, b)] / (p[a] + p[b]) for b in nodes if (a, b) in N)
        q[a] = W[a] / s if s else p[a]
    g = math.exp(sum(math.log(v) for v in q.values()) / len(q)); p = {k: v / g for k, v in q.items()}
print('\n==== Bradley-Terry 评分(400·log10, 几何均值 = 0;终评估计量同族)')
for t in sorted(nodes, key=lambda t: -p[t]): print('  %-7s %+7.0f   (%d 条边, %d 局)' % (t, 400 * math.log10(p[t]), sum(1 for e in E if t in e), sum(n for e, (w, n) in E.items() if t in e)))

# ④ 人群情景期望胜率
Wt = json.load(open(os.environ.get('SCEN', IDX + '/panel_weights.json')))
scen = {'现人群权重': Wt, '全 V48': {'v48': 1.0}, '全最新公开 fork(V46/V47/V48/pipe8/k0006/v44y4 均分)': {'v46': 1/6, 'v47': 1/6, 'v48': 1/6, 'pipe8': 1/6, 'k0006': 1/6, 'v44y4': 1/6},
        '公开面板均匀': {t: 1.0 for t in PUB}, '旧 V43 fork 主体(v43/v44/pipe4)': {'v43': .5, 'v44': .25, 'pipe4': .25}}
print('\n==== 候选对人群情景的期望胜率(缺边的对手用 BT 预测值补, 标 *)')
print('  %-8s' % '候选' + ''.join('%22s' % s[:20] for s in scen))
for c in CANDS:
    if c not in nodes: continue
    row = []
    for s, wt in scen.items():
        acc = tw = 0.0; star = ''
        for o, w in wt.items():
            if o == c or o not in nodes: continue
            x = wr(c, o)
            if x is None: x = (p[c] / (p[c] + p[o]), 0); star = '*'
            acc += w * x[0]; tw += w
        row.append('%20.1f%%%s' % (100 * acc / tw if tw else float('nan'), star or ' '))
    print('  %-8s' % c + ''.join(row))

# ⑤ 终票两张的互补度: 榜取队内最好的一张 ⇒ 对每个对手取两张里的较高胜率, 再按情景加权;报最优对 + h6c 固定时的最佳搭档
print('\n==== 两张终票互补度(每对手取两张里较高的胜率, 情景加权;缺边用 BT 预测)')
def pair_val(c1, c2, wt):
    acc = tw = 0.0
    for o, w in wt.items():
        if o in (c1, c2) or o not in nodes: continue
        vs = []
        for c in (c1, c2):
            x = wr(c, o); vs.append(x[0] if x else p[c] / (p[c] + p[o]))
        acc += w * max(vs); tw += w
    return acc / tw if tw else float('nan')
for s, wt in scen.items():
    best = max(((c1, c2) for c1, c2 in itertools.combinations([c for c in CANDS if c in nodes], 2)), key=lambda t: pair_val(*t, wt))
    mate = max((c for c in CANDS if c in nodes and c != 'h6c'), key=lambda c: pair_val('h6c', c, wt)) if 'h6c' in nodes else None
    print('  %-22s 最优对 %s+%s = %.1f%%;h6c 固定时最佳搭档 %s = %.1f%%(h6c 单张 %.1f%%)' % (s[:20], best[0], best[1], 100 * pair_val(*best, wt), mate, 100 * pair_val('h6c', mate, wt) if mate else float('nan'), 100 * pair_val('h6c', 'h6c', wt)))
