# 规则冲突计数器: 在一局里数三类冲突事件
#  C4  饲养员(索引 < n_keep)在「仓有动物且有空棚」的小时里 移动/取动物(被通用②抢占)
#  C12 浇水员当小时 FERTILIZE 而全场仍有非新种未浇株(施肥抢在浇水前)
#  C7  h23 手中种子数(买了种不下 = 买种分母与可种格分母不一致)
# 用法: python conflict_count.py agent.py seed [opp=pass]
import sys
from collections import Counter
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2]); opp = sys.argv[3] if len(sys.argv) > 3 else 'pass'
env = make('kaggriculture', configuration={'seed': seed}); env.run([path, opp])
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
c = Counter()
for si in range(1, len(env.steps)):
    ob = env.steps[si - 1][0]['observation']; me = ob['farms'][0]; priv = ob['private']; shed = priv.get('shed') or {}
    a = env.steps[si][0].get('action') or {}
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    units = 1 + len(me['hands'])
    n_anim = shed_anim = 0; empty_p = 0; unw_old = 0
    for row in me['tiles']:
        for t in row:
            if not isinstance(t, dict): continue
            if t.get('animal'): n_anim += 1
            elif t.get('kind') in ('PASTURE', 'COOP'): empty_p += 1
            elif t.get('kind') == 'PLANT' and not t.get('watered_today') and ob['day'] - t.get('planted_day', ob['day']) > 0: unw_old += 1
    shed_anim = shed.get('COW', 0) + shed.get('SHEEP', 0) + shed.get('GOOSE', 0)
    owned = n_anim + shed_anim + sum(iv.get('COW', 0) + iv.get('SHEEP', 0) + iv.get('GOOSE', 0) for iv in priv.get('inventories') or [])
    n_keep = min(max(1 if owned else 0, -(-owned // 3)), max(1, units // 2))
    for i, o in enumerate(ops):
        if not o: continue
        if i < n_keep and shed_anim > 0 and empty_p > 0 and (o[0] in MOVES or (o[0] == 'PICKUP' and o[1] in ('COW', 'SHEEP', 'GOOSE'))):
            c['C4 饲养员被取动物抢占(小时)'] += 1
        if i >= n_keep and o[0] == 'FERTILIZE' and unw_old > 0:
            c['C12 施肥时仍有未浇老株(次)'] += 1
    if ob['hour'] == 23:
        c['C7 h23 手中种子(颗·日)'] += sum((priv.get('seeds') or {}).values())
print('== %s seed%d vs %s final %.0f ==' % (path, seed, opp, env.state[0]['reward'] or 0))
for k in sorted(c): print('  %-32s %d' % (k, c[k]))
