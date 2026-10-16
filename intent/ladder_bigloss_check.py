# -*- coding: utf-8 -*-
# 0926: 大负局开局体检 —— 双方 d0-d2 每步末现金、雇工被拒、d0-d3 畜出逃、第 0/1 步市场单(kagsim_tel2 双方真实动作重放)
import sys, os, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
for fp in sys.argv[1:]:
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; ST = J['steps']
    mine = [s for s in (0, 1) if names and names[s] in MY]
    if len(mine) != 1: continue
    me = mine[0]; op = 1 - me
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(ST[-1][0]['observation']['town']['unlocked_shops']); g = kagsim.Game(int(J['info']['seed']))
    cash = []; esc = []
    for t in range(96):
        g.step(acts[0][t], acts[1][t])
        f = g.observe(0)['farms']
        if t in (0, 1, 2, 23, 24, 25, 47, 48, 71): cash.append((t, int(f[me]['money']), int(f[op]['money'])))
        if t % 24 == 23:
            a, b = g.telemetry(me), g.telemetry(op)
            esc.append((t // 24, sum(a['animal_escaped'].values()), sum(b['animal_escaped'].values()), a['refused_hire'], b['refused_hire'], a['refused_buy_animal'], b['refused_buy_animal']))
    kagsim.set_shop_schedule([])
    fin = ST[-1][0]['observation']['farms']
    print('== %s 对手 %s 终局差 %+.0f' % (os.path.basename(fp)[:-5], names[op], fin[me]['money'] - fin[op]['money']))
    print('   第0步 我 %s | 对 %s' % (acts[me][0].get('market'), acts[op][0].get('market')))
    print('   第1步 我 %s | 对 %s' % (acts[me][1].get('market'), acts[op][1].get('market')))
    print('   现金(步, 我, 对):', cash)
    print('   每日末(天, 出逃 我/对, 雇工被拒 我/对, 买畜被拒 我/对):', esc)
