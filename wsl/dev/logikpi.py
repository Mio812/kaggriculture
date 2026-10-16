# 物流KPI台: 逐日量化执行层质量, 用于内核开发对照
import sys, importlib.util
from collections import Counter
from kaggle_environments import make

def kpi(agent_path, seed=300001):
    spec = importlib.util.spec_from_file_location('m', agent_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    env = make('kaggriculture', configuration={'seed': seed})
    env.run([agent_path, 'pass'])
    days = {}
    op_cnt = Counter()
    for si in range(len(env.steps)):
        ob = env.steps[si][0]['observation']
        d, h = ob['day'], ob['hour']
        # 重放决策统计op分布
        try:
            act = mod.agent(ob)
            ops = [act['farmer'][0]] + [x[0] for x in act.get('hands', [])]
            for o in ops:
                op_cnt[(d, o)] += 1
        except Exception:
            pass
        if h == 23:
            f = ob['farms'][0]
            plants = unw = fed = unfed = fert_left = 0
            backlog = 0
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict):
                        if t.get('kind') == 'PLANT':
                            plants += 1
                            if not t.get('watered_today'): unw += 1
                            if t.get('yield_units', 0) > 0 or (t.get('crop') == 'MELON' and d - t.get('planted_day', d) >= 10):
                                backlog += 1
                        elif t.get('animal'):
                            if t.get('fed_today'): fed += 1
                            else: unfed += 1
                            if t.get('fertilizer_available'): fert_left += 1
                            if t.get('yield_units', 0) > 0: backlog += 1
            days[d] = dict(plants=plants, unwatered=unw, fed=fed, unfed=unfed,
                           fert_missed=fert_left, backlog=backlog, money=f['money'])
    return days, op_cnt, env.state[0]['reward']

for path in sys.argv[1:]:
    days, ops, final = kpi(path)
    print('====', path, ' 终局:', final)
    print('%3s %5s %6s %6s %7s %6s %8s' % ('day', '田数', '未浇', '未喂', '漏肥', '积压', '钱'))
    for d in (2, 5, 8, 11, 14, 18, 22, 26):
        r = days.get(d)
        if not r: continue
        print('%3d %5d %6d %6d %7d %6d %8.0f' % (d, r['plants'], r['unwatered'], r['unfed'], r['fert_missed'], r['backlog'], r['money']))
    tot = Counter()
    for (d, o), n in ops.items():
        tot[o] += n
    total_ops = sum(tot.values())
    move = sum(tot[o] for o in ('NORTH', 'SOUTH', 'EAST', 'WEST'))
    print('op分布: 走路%.0f%% PASS%.0f%% 浇水%.0f%% 收获%.0f%% 喂%.0f%% 肥%.0f%% 种%.0f%%' % (
        100*move/total_ops, 100*tot['PASS']/total_ops, 100*tot['WATER']/total_ops,
        100*tot['HARVEST']/total_ops, 100*tot['FEED']/total_ops,
        100*tot['COLLECT_FERTILIZER']/total_ops, 100*tot['PLANT']/total_ops))
