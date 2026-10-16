# -*- coding: utf-8 -*-
# 0926: 天梯负局里双方畜群: 买畜件数(按实际成交 = 遥测 spend_animal / 单价近似, 另数买畜单)、各畜产品产量、照料/喂食次数(d6 后)
import sys, os, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'))
for fp in sorted(glob.glob(os.path.join(D, '1*.json'))):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; ST = J['steps']
    mine = [s for s in (0, 1) if names and names[s] in MY]
    if len(mine) != 1: continue
    me = mine[0]; op = 1 - me
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(ST[-1][0]['observation']['town']['unlocked_shops']); g = kagsim.Game(int(J['info']['seed']))
    herd = {}
    for t in range(719):
        if t == 144:
            o = g.observe(0)['farms']; nd = sum(1 for y in range(10) for x in range(10) if cell(o[me]['tiles'][y][x]) != cell(o[op]['tiles'][y][x])); lead = o[me]['money'] - o[op]['money']
        if t in (216, 432, 600):
            f = g.observe(0)['farms']
            herd[t] = [collections.Counter(c.get('animal') for row in f[s]['tiles'] for c in row if isinstance(c, dict) and c.get('animal')) for s in (me, op)]
        g.step(acts[0][t], acts[1][t])
    kagsim.set_shop_schedule([])
    typ = 'nonmirror' if nd > 0 else ('self' if abs(lead) < 0.5 else 'lock')
    a, b = g.telemetry(me), g.telemetry(op)
    care = [sum(1 for t in range(144, 719) for w in [acts[s][t].get('farmer') or []] + list(acts[s][t].get('hands') or []) if w and w[0] == 'CARE') for s in (me, op)]
    fmt = lambda c: '牛%d羊%d鹅%d' % (c.get('COW', 0), c.get('SHEEP', 0), c.get('GOOSE', 0))
    print('%s %-5s %-14s | 畜群 d9 我 %s 对 %s · d18 我 %s 对 %s · d25 我 %s 对 %s | 产 蛋/奶/毛 我 %d/%d/%d 对 %d/%d/%d | 照料 我 %d 对 %d' % (
        os.path.basename(fp)[:-5], typ, names[op][:14], fmt(herd[216][0]), fmt(herd[216][1]), fmt(herd[432][0]), fmt(herd[432][1]), fmt(herd[600][0]), fmt(herd[600][1]),
        a['produced_by_item']['EGG'], a['produced_by_item']['MILK'], a['produced_by_item']['WOOL'], b['produced_by_item']['EGG'], b['produced_by_item']['MILK'], b['produced_by_item']['WOOL'], care[0], care[1]))
