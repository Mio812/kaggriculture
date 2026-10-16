# -*- coding: utf-8 -*-
# 0926: 终局(最后一步后)双方地里没收的产出(作物 yield_units / 畜产品 yield_units)与仓里/背包里没卖掉的货(kagsim_tel2 双方真实动作重放)
import sys, os, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
tot = collections.Counter()
for fp in sorted(glob.glob(os.path.join(D, '1*.json'))):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; ST = J['steps']
    mine = [s for s in (0, 1) if names and names[s] in MY]
    if len(mine) != 1: continue
    me = mine[0]; op = 1 - me
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(ST[-1][0]['observation']['town']['unlocked_shops']); g = kagsim.Game(int(J['info']['seed']))
    field_at = {}
    for t in range(719):
        if t in (648, 696):
            f = g.observe(0)['farms']
            field_at[t] = [collections.Counter((c.get('crop') or c.get('animal')) for row in f[s]['tiles'] for c in row
                                              if isinstance(c, dict) and (c.get('crop') == 'TOMATO')) for s in (me, op)]
        g.step(acts[0][t], acts[1][t])
    out = []
    for s in (me, op):
        o = g.observe(s); f = o['farms'][s]
        left = collections.Counter()
        for row in f['tiles']:
            for c in row:
                if isinstance(c, dict) and int(c.get('yield_units') or 0) > 0:
                    left[c.get('crop') or ('产:' + str(c.get('animal')))] += int(c['yield_units'])
        shed = {k: v for k, v in o['private']['shed'].items() if v and k not in ('GOOSE', 'COW', 'SHEEP')}
        bag = collections.Counter()
        for inv in o['private']['inventories']: bag.update({k: v for k, v in inv.items() if v})
        out.append((dict(left), shed, dict(bag)))
    kagsim.set_shop_schedule([])
    print('%s %-14s | 我: 地里 %s 仓 %s 包 %s | 对: 地里 %s 仓 %s 包 %s | 番茄格 d27 我 %d 对 %d' % (
        os.path.basename(fp)[:-5], names[op][:14], out[0][0], out[0][1], out[0][2], out[1][0], out[1][1], out[1][2],
        sum(field_at[648][0].values()), sum(field_at[648][1].values())))
