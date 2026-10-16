# 「为什么手里有种、地里有空格, 却不种」—— 在父版本(mode 0 行为)上数拍卖席位:
# 每个存在种植选项的小时, 记下该选项的最高分, 与本小时实际中标的全部动作分数/种类.
# 输出: 种植分在中标序列里的名次分布 + 压在它上面的活计种类占比.
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[:4]
rows = []
for tp in TAPES:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(os.path.join(DEV, 'vN30a.py'), 'c')
    a._P.update({'sched_mode': 1, 'sm_replant': 0, 'sm_chain': 0, 'sm_labor': 0, 'sm_reserve': 0, 'sm_probe': 2})
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tp))['seed'])
    for _ in range(719): g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    rows += a._PROBE.get('rows', [])

n = len(rows)
planted = sum(1 for r in rows if any(k in ('plant', 'plantc') for _, k in r[1]))
above = collections.Counter(); above_n = []
nofree = 0
for pb, asg, nfree, nseed in rows:
    hi = [k for s, k in asg if s > pb and k not in ('plant', 'plantc')]
    above_n.append(len(hi))
    for k in hi: above[k] += 1
print('存在种植选项的小时 = %d (4 条带, h<=20)' % n)
print('  其中本小时真的种了 = %d (%.1f%%)' % (planted, 100.0 * planted / max(1, n)))
print('  中标序列里分数高于「最好种植选项」的活计: 平均 %.2f 个/小时' % (st.mean(above_n)))
print('  这些活计的种类占比: %s' % ', '.join('%s %.1f%%' % (k, 100.0 * v / max(1, sum(above.values()))) for k, v in above.most_common(12)))
print('  最好种植选项分数 中位数 %.0f / 均值 %.0f;  可种空格数 中位 %.0f;  在手种子 中位 %.0f' % (
    st.median([r[0] for r in rows]), st.mean(r[0] for r in rows), st.median([r[2] for r in rows]), st.median([r[3] for r in rows])))
zero = sum(1 for r in rows if len(r[1]) == 0)
full = sum(1 for r in rows if len(r[1]) >= 1 and all(s > r[0] for s, k in r[1]))
print('  本小时零中标(全员无正效用)的小时 = %d;  本小时全部中标分都高于种植 = %d (%.1f%%)' % (zero, full, 100.0 * full / max(1, n)))
