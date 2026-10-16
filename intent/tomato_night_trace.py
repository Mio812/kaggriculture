# -*- coding: utf-8 -*-
# 0926: 番茄收官缺口逐晚追踪 —— 天梯回放双方真实动作(steps[t+1].action)在 kagsim_tel2 重放, 每晚 h23 结算前对双方每块番茄格记:
#   当天浇过?施肥有效(fertilized_until_day ≥ 当天)?结算后 yield 增量;以及当天双方 FERTILIZE / WATER 番茄格动作数、背包肥存量。
#   用法: python intent/tomato_night_trace.py <replay.json> [d0=17] [d1=29]
import sys, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
F = sys.argv[1]; D0 = int(sys.argv[2]) if len(sys.argv) > 2 else 17; D1 = int(sys.argv[3]) if len(sys.argv) > 3 else 29
MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
J = json.load(open(F)); names = J['info'].get('TeamNames') or []; ST = J['steps']
me = [s for s in (0, 1) if names[s] in MY][0]; op = 1 - me
acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
kagsim.set_shop_schedule(ST[-1][0]['observation']['town']['unlocked_shops']); g = kagsim.Game(int(J['info']['seed']))
def tomatoes(f):
    return {(x, y): c for y, row in enumerate(f['tiles']) for x, c in enumerate(row) if isinstance(c, dict) and c.get('crop') == 'TOMATO'}
day_ops = {0: {}, 1: {}}
for t in range(719):
    d = t // 24
    if D0 <= d <= D1:
        for s in (0, 1):
            f = g.observe(s)['farms'][s]; pos = [f['farmer']] + list(f['hands'])
            cmds = [acts[s][t].get('farmer') or ['PASS']] + list(acts[s][t].get('hands') or [])
            tm = tomatoes(f)
            for i, c in enumerate(cmds[:len(pos)]):
                if c and c[0] in ('WATER', 'FERTILIZE', 'HARVEST') and tuple(pos[i]) in tm:
                    k = (d, c[0]); day_ops[s][k] = day_ops[s].get(k, 0) + 1
    if t % 24 == 23 and D0 <= d <= D1:
        pre = [tomatoes(g.observe(s)['farms'][s]) for s in (0, 1)]
        fert_bag = [sum(inv.get('FERTILIZER', 0) for inv in g.observe(s)['private']['inventories']) for s in (0, 1)]
        g.step(acts[0][t], acts[1][t])
        post = [tomatoes(g.observe(s)['farms'][s]) for s in (0, 1)]
        row = []
        for s in (me, op):
            P, Q = pre[s], post[s]
            wat = sum(1 for c in P.values() if c.get('watered_today')); fer = sum(1 for c in P.values() if int(c.get('fertilized_until_day', -1)) >= d)
            both = sum(1 for c in P.values() if c.get('watered_today') and int(c.get('fertilized_until_day', -1)) >= d)
            gain = sum(max(0, int(Q.get(k, {}).get('yield_units', 0) or 0) - int(v.get('yield_units', 0) or 0)) for k, v in P.items())
            row.append('%d格 浇%d 肥%d 浇且肥%d 产+%d | 当天 浇%d 施肥%d 收%d | 背包肥%d' % (len(P), wat, fer, both, gain, day_ops[s].get((d, 'WATER'), 0), day_ops[s].get((d, 'FERTILIZE'), 0), day_ops[s].get((d, 'HARVEST'), 0), fert_bag[s]))
        print('d%-2d 我: %s  ||  对: %s' % (d, row[0], row[1]))
    else:
        g.step(acts[0][t], acts[1][t])
kagsim.set_shop_schedule([])
a, b = g.telemetry(me), g.telemetry(op)
print('番茄总产 我 %d 对 %d | 番茄卖出 我 %d 对 %d | 番茄收入 我 %.0f 对 %.0f' % (a['produced_by_item']['TOMATO'], b['produced_by_item']['TOMATO'], a['sold_by_item']['TOMATO'], b['sold_by_item']['TOMATO'], a['sell_rev_by_item']['TOMATO'], b['sell_rev_by_item']['TOMATO']))
