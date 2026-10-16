# 直证 labor_fac 是否惰性: 逐小时同时算旧式(n_plots vs plant_labor_k*(n_units-1))与新式(待办养护/人 vs plant_load_k),
# 报两者取值分布与不一致小时数. 不推断, 只数.
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[:6]
tot = {}
for tp in TAPES:
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(os.path.join(DEV, 'vN30a.py'), 'c')
    a._P.update({'sched_mode': 1, 'sm_replant': 0, 'sm_chain': 0, 'sm_reserve': 0, 'sm_labor': 1, 'sm_probe': 1})
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tp))['seed'])
    for _ in range(719): g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    for k, v in a._PROBE.items(): tot[k] = tot.get(k, 0) + v
n = tot.pop('n')
print('小时数 %d(%d 条带)' % (n, len(TAPES)))
print('  旧式 labor_fac 取值分布: %s' % {k: '%d (%.1f%%)' % (v, 100.0 * v / n) for k, v in sorted(tot.items()) if k.startswith('old_')})
print('  新式 labor_fac 取值分布: %s' % {k: '%d (%.1f%%)' % (v, 100.0 * v / n) for k, v in sorted(tot.items()) if k.startswith('new_')})
print('  两式不一致小时数 = %d (%.2f%%)' % (tot['diff'], 100.0 * tot['diff'] / n))
print('  新式判据均值 待办养护/人 = %.2f (门槛 8.0)   旧式判据均值 n_plots/(n_units-1) = %.2f (门槛 6.0)' % (tot['upk'] / n, tot['nplots_thr'] / n))
