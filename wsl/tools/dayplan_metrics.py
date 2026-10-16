#!/usr/bin/env python3
"""dayplan_metrics.py: 日排班(dayplan)机械尺验收工具(STRATEGY.md §"0904 日排班执行器规格")。

用法:
    python dayplan_metrics.py cand1.py cand2.py ...

对每个候选(dev/ 下的文件名或绝对路径), 在种子 1590000/1610000/1520000 x 对手 vF1_r5.py(候选恒坐 0 号席位,
kagsim.set_fixed_shops(True))各跑一整局(720 步), 逐步拦截候选自己返回的动作字典(farmer/hands/market)计数,
并在每天 h23 对候选自家 farms[0] 快照:
  - 莓产出夜覆盖率: age in {9,11,13,15} 的草莓格, fertilized_until_day>=day 且 watered_today 的比例
  - 未喂动物夜: day>0 时 fed_today=False 的动物格数 / 动物格总数(汇总全程逐日 h23 快照)
  - DIG/PASS/DROP/PICKUP/移动(NORTH/SOUTH/EAST/WEST) 动作计数(farmer+hands 全部单位, 全程 720 步)
  - MILK/WOOL/STRAWBERRY/WHEAT 累计卖出件数(读 market 列表里的 SELL 项)
终局钱数(我方/对手)也一并报出。逐候选逐种子打印一行, 末尾打印按候选汇总的均值表。
"""
import sys, os, time, importlib.util
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS_DIR)
import kagsim

DEV = '/home/mio/kaggriculture/dev'
SEEDS = [1590000, 1610000, 1520000]
if os.environ.get('DP_SEEDS'):   # 可选覆盖(0904 v2 9 城确认用), 不传时行为不变
    SEEDS = [int(s) for s in os.environ['DP_SEEDS'].split(',') if s.strip()]
OPP = 'vF1_r5.py'
STRAW_AGES = (9, 11, 13, 15)


def resolve(name):
    if os.path.isabs(name) and os.path.exists(name):
        return name
    p = os.path.join(DEV, name)
    assert os.path.exists(p), '找不到候选文件: %s' % name
    return p


def load_agent(path, tag):
    spec = importlib.util.spec_from_file_location('dpm_%s_%d' % (tag, int(time.time() * 1e6) % 10 ** 9), path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def _classify(op):
    if not op: return 'other'
    k = op[0]
    if k in ('NORTH', 'SOUTH', 'EAST', 'WEST'): return 'move'
    if k in ('DIG', 'PASS', 'DROP', 'PICKUP'): return k
    return 'other'


def run_one(cand_path, opp_path, seed):
    kagsim.set_fixed_shops(True)
    A = load_agent(cand_path, 'c')
    B = load_agent(opp_path, 'o')
    g = kagsim.Game(seed)
    act_count = {'DIG': 0, 'PASS': 0, 'DROP': 0, 'PICKUP': 0, 'move': 0, 'other': 0}
    sold = {'MILK': 0, 'WOOL': 0, 'STRAWBERRY': 0, 'WHEAT': 0}
    fert_have = water_have = straw_cov_tot = 0
    animal_unfed = animal_tot = 0
    t0 = time.time()
    for step in range(720):
        obs0 = g.observe(0); obs1 = g.observe(1)
        day, hour = obs0['day'], obs0['hour']
        act0 = A.agent(obs0)
        act1 = B.agent(obs1)
        for op in [act0.get('farmer')] + list(act0.get('hands') or []):
            act_count[_classify(op)] += 1
        for m in (act0.get('market') or []):
            if m and m[0] == 'SELL' and m[1] in sold:
                sold[m[1]] += m[2]
        if hour == 23:
            tiles = obs0['farms'][0]['tiles']
            for row in tiles:
                for t in row:
                    if not isinstance(t, dict): continue
                    if t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY':
                        age = day - t.get('planted_day', day)
                        if age in STRAW_AGES:
                            straw_cov_tot += 1
                            if t.get('fertilized_until_day', -1) >= day: fert_have += 1
                            if t.get('watered_today', False): water_have += 1
                    elif t.get('kind') in ('PASTURE', 'COOP') and t.get('animal') and day > 0:
                        animal_tot += 1
                        if not t.get('fed_today', False): animal_unfed += 1
        g.step(act0, act1)
    t1 = time.time()
    final0 = g.observe(0)['farms'][0]['money']
    final1 = g.observe(1)['farms'][1]['money']
    return {
        'money_me': final0, 'money_opp': final1,
        'fert_rate': (fert_have / straw_cov_tot if straw_cov_tot else float('nan')),
        'water_rate': (water_have / straw_cov_tot if straw_cov_tot else float('nan')),
        'straw_cov_n': straw_cov_tot,
        'unfed_rate': (animal_unfed / animal_tot if animal_tot else float('nan')),
        'unfed_n': animal_unfed, 'animal_n': animal_tot,
        'DIG': act_count['DIG'], 'PASS': act_count['PASS'], 'DROP': act_count['DROP'], 'PICKUP': act_count['PICKUP'], 'move': act_count['move'],
        'sold': sold, 'wall_s': t1 - t0,
    }


def main():
    cands = sys.argv[1:]
    if not cands:
        print('用法: python dayplan_metrics.py cand1.py cand2.py ...'); sys.exit(1)
    rows = {}
    for c in cands:
        cp = resolve(c)
        op = resolve(OPP)
        print('=== 候选 %s (vs %s, fixed_shops) ===' % (c, OPP))
        results = []
        for seed in SEEDS:
            r = run_one(cp, op, seed)
            results.append(r)
            print('  seed=%d money me=%.0f op=%.0f fert=%.1f%% water=%.1f%%(n=%d) unfed=%.1f%%(%d/%d) DIG=%d PASS=%d DROP=%d PICKUP=%d move=%d sold(MILK=%d WOOL=%d STRAW=%d WHEAT=%d) wall=%.2fs' % (
                seed, r['money_me'], r['money_opp'], 100 * r['fert_rate'], 100 * r['water_rate'], r['straw_cov_n'],
                100 * r['unfed_rate'], r['unfed_n'], r['animal_n'], r['DIG'], r['PASS'], r['DROP'], r['PICKUP'], r['move'],
                r['sold']['MILK'], r['sold']['WOOL'], r['sold']['STRAWBERRY'], r['sold']['WHEAT'], r['wall_s']))
        rows[c] = results
        print()

    print('==== 汇总(候选内 3 城均值) ====')
    hdr = '%-14s %10s %10s %8s %8s %8s %6s %6s %6s %6s %6s %8s %8s %8s %8s %7s' % (
        'candidate', 'money_me', 'money_opp', 'fert%', 'water%', 'unfed%', 'DIG', 'PASS', 'DROP', 'PICKUP', 'move', 'sold_MILK', 'sold_WOOL', 'sold_STRAW', 'sold_WHEAT', 'wall_s')
    print(hdr)
    for c, results in rows.items():
        n = len(results)
        avg = lambda f: sum(f(r) for r in results) / n
        print('%-14s %10.0f %10.0f %7.1f%% %7.1f%% %7.1f%% %6.1f %6.1f %6.1f %6.1f %6.1f %9.1f %9.1f %10.1f %10.1f %7.2f' % (
            c, avg(lambda r: r['money_me']), avg(lambda r: r['money_opp']), 100 * avg(lambda r: r['fert_rate']), 100 * avg(lambda r: r['water_rate']), 100 * avg(lambda r: r['unfed_rate']),
            avg(lambda r: r['DIG']), avg(lambda r: r['PASS']), avg(lambda r: r['DROP']), avg(lambda r: r['PICKUP']), avg(lambda r: r['move']),
            avg(lambda r: r['sold']['MILK']), avg(lambda r: r['sold']['WOOL']), avg(lambda r: r['sold']['STRAWBERRY']), avg(lambda r: r['sold']['WHEAT']),
            avg(lambda r: r['wall_s'])))


if __name__ == '__main__':
    main()
