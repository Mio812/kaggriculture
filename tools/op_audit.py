# 自身bug猎手: 操作合法性审计 - 逐步核对我方每个动作的引擎前置条件, 统计被静默吞掉的无效操作
# 用法: python op_audit.py agent.py [seed]
import sys, os, importlib.util
from collections import Counter
from kaggle_environments import make

DEV = '/home/mio/kaggriculture/dev'
cand = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 880000
spec = importlib.util.spec_from_file_location('m', os.path.join(DEV, cand))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
env = make('kaggriculture', configuration={'seed': seed})
env.run([os.path.join(DEV, cand), 'pass'])

SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
bad = Counter(); good = Counter()
for si in range(len(env.steps)):
    ob = env.steps[si][0]['observation']
    try:
        act = mod.agent(ob)
    except Exception as e:
        bad[('AGENT_EXC', str(e)[:30])] += 1; continue
    me = ob['farms'][0]
    priv = ob['private']
    tiles = me['tiles']
    seeds_ = priv.get('seeds') or {}
    shed_ = priv.get('shed') or {}
    invs = priv.get('inventories') or [{}]
    poss = [me['farmer']] + list(me['hands'])
    ops = [act.get('farmer')] + list(act.get('hands') or [])
    day = ob['day']
    for ui, op in enumerate(ops):
        if not op or ui >= len(poss): continue
        o = op[0]
        x, y = poss[ui]
        t = tiles[y][x]
        inv = invs[ui] if ui < len(invs) else {}
        def is_plant(): return isinstance(t, dict) and t.get('kind') == 'PLANT'
        def is_animal(): return isinstance(t, dict) and t.get('animal')
        ok = True
        if o == 'WATER': ok = is_plant() and not t.get('watered_today')
        elif o == 'HARVEST': ok = isinstance(t, dict) and t.get('yield_units', 0) > 0 and (not is_plant() or day - t.get('planted_day', day) >= {'WHEAT':2,'CARROT':2,'TOMATO':8,'STRAWBERRY':10,'MELON':6}.get(t.get('crop',''),0))
        elif o == 'PLANT': ok = (t is None) and seeds_.get(op[1] if len(op)>1 else '', 0) > 0
        elif o == 'FEED': ok = is_animal() and not t.get('fed_today') and inv.get('WHEAT', 0) > 0
        elif o == 'CARE': ok = is_animal() and not t.get('cared_today')
        elif o == 'COLLECT_FERTILIZER': ok = is_animal() and t.get('fertilizer_available')
        elif o == 'FERTILIZE': ok = is_plant() and inv.get('FERTILIZER', 0) > 0
        elif o == 'DIG': ok = isinstance(t, dict) and 'animal' not in t
        elif o == 'PICKUP': ok = (x, y) in SHED and shed_.get(op[1] if len(op)>1 else '', 0) > 0
        elif o == 'DROP': ok = (x, y) in SHED or (isinstance(t, dict) and 'animal' not in t and t.get('kind') in ('PASTURE','COOP'))
        elif o == 'PLACE': ok = isinstance(t, dict) and t.get('kind') in ('PASTURE','COOP') and 'animal' not in t and inv.get(op[1] if len(op)>1 else '', 0) > 0
        elif o == 'BUILD_PASTURE' or o == 'BUILD_COOP': ok = t is None
        (good if ok else bad)[o] += 1
print('==== %s seed%d final %.0f ====' % (cand, seed, env.state[0]['reward'] or 0))
tot_bad = sum(bad.values()); tot = tot_bad + sum(good.values())
print('无效操作 %d / 总操作 %d (%.1f%%)' % (tot_bad, tot, 100.0 * tot_bad / max(1, tot)))
for k, v in bad.most_common(12):
    print('  无效 %-22s %d' % (k, v))
