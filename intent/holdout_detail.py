# -*- coding: utf-8 -*-
# 真·留出集逐对手明细 + 关键风险假设检验:
#   H: vN22c 的收益是不是「只赢弱对手、对强对手更差」? 若是, 天梯上会打折甚至反向。
import json, collections, math
D = json.load(open('/mnt/d/kaggle/data/index/clean_holdout_0909.json'))
A, B = D['vN22a'], D['vN22c']
pool = D['pool']
g = collections.defaultdict(list)
for (tp, nm, s), a, b in zip(pool, A, B):
    g[nm].append((a, b))
print('=' * 88)
print('真·留出集 22 个对手逐个明细(按 vN22a 的钱差排序 = 对手强度代理)')
print('=' * 88)
print('%-24s %4s %10s %10s %9s   %s' % ('对手', '局', 'vN22a钱差', 'vN22c钱差', 'Δ', '席位胜 a->c'))
rows = []
for nm, v in sorted(g.items(), key=lambda x: sum(a for a, b in x[1]) / len(x[1])):
    ma = sum(a for a, b in v) / len(v); mb = sum(b for a, b in v) / len(v)
    wa = sum(1 for a, b in v if a > 0); wb = sum(1 for a, b in v if b > 0)
    rows.append((nm, len(v), ma, mb, wa, wb))
    print('%-24s %4d %10.0f %10.0f %+9.0f   %d->%d %s'
          % (nm[:24], len(v), ma, mb, mb - ma, wa, wb,
             '★翻正' if wb > wa else ('⛔丢' if wb < wa else '')))
print()
print('=' * 88)
print('风险检验: Δ(vN22c−vN22a) 与 对手强度(−vN22a钱差)的关系')
print('=' * 88)
xs = [-r[2] for r in rows]           # 对手强度代理: vN22a 输得越多 => 对手越强
ys = [r[3] - r[2] for r in rows]
n = len(xs)
mx, my = sum(xs)/n, sum(ys)/n
sx = math.sqrt(sum((x-mx)**2 for x in xs)/(n-1)); sy = math.sqrt(sum((y-my)**2 for y in ys)/(n-1))
r = sum((x-mx)*(y-my) for x, y in zip(xs, ys))/((n-1)*sx*sy)
print('  Pearson r = %+.3f  (n=%d 个对手)' % (r, n))
print('  => %s' % ('★ 对手越强, vN22c 增益越大 —— 与「只欺负弱者」相反' if r > 0.2 else
                   ('⛔ 对手越强, vN22c 增益越小 —— 天梯上会打折' if r < -0.2 else '无明显关系')))
print()
# 按「vN22a 是否已经赢」分层
win0 = [r2 for r2 in rows if r2[2] > 0]
los0 = [r2 for r2 in rows if r2[2] <= 0]
for tag, rr in (('vN22a 原本就赢的对手', win0), ('vN22a 原本就输的对手', los0)):
    if not rr: continue
    print('  %-20s %2d 个: Δ钱 %+8.0f/对手   席位胜 %d -> %d'
          % (tag, len(rr), sum(x[3]-x[2] for x in rr)/len(rr),
             sum(x[4] for x in rr), sum(x[5] for x in rr)))
print()
print('=' * 88)
print('⚠️ keiz 录带的效力说明')
print('=' * 88)
print('  vN22a 对 keiz 录带 8/12 胜 —— 而 keiz 天梯 ~3000 分、我方 ~1476。')
print('  这与 kaggri-doctrine 三·2「反应式高手的录像离开原对局即崩」一致:')
print('  keiz 是反应式 agent(memory: keiz-dissection-facts), 其录带 = 固定动作序列,')
print('  换了对手后不再对局面反应 => 录带 keiz ≠ 真 keiz, 该行不能当强度证据。')
print('  但「vN22c 在高产出对手面前变差」这一信号本身仍需另证(见上面的 r)。')
