# -*- coding: utf-8 -*-
# vX 逐局逐日诊断:23 局同种子串行跑, 读 agent 的 S['diag'], 打印 d3/d6/d9/d12/d15/d20 的 钱/畜/未喂/雇/丢 与终局。用法: VX_PLAN=.. python intent/vx_diag23.py <agent.py>
import sys, os, json, glob, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
AN = '/mnt/d/kaggle/data/analysis'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
spec = importlib.util.spec_from_file_location('vxdiag', sys.argv[1]); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
pool = sorted(f for d in ('ladder_opp_tapes_mine', 'ladder_opp_tapes_high') for f in glob.glob(AN + '/' + d + '/*.json'))
DAYS = (3, 6, 9, 12, 15, 20, 25)
print('%-7s %6s %6s | %s' % ('对手', '我k', '对手k', ' | '.join('d%02d 钱k/畜+仓/未喂/雇/丢/莓' % d for d in DAYS)))
for p in pool:
    j = json.load(open(p)); sp = int(j.get('seat', 0)); me = 1 - sp
    M.S.clear(); M.S['day'] = -1
    g = kagsim.Game(int(j['seed']))
    for i in range(719):
        o = g.observe(me)
        try:
            A = M.agent(o)
        except Exception as e:
            A = dict(PASS)
        b = j['tape'][i] if i < len(j['tape']) else PASS
        g.step(b, A) if sp == 0 else g.step(A, b)
    f = g.observe(0)['farms']; D = M.S.get('diag', {})
    cells = []
    for d in DAYS:
        x = D.get(d)
        cells.append('%5.1f/%2d+%d/%d/%2d/%2d/%2d' % (x['money'] / 1000, x['anim'], x['shed_anim'], x['unfed'], x['hires'], x['dropped'], x['straw']) if x else '-')
    print('%-7s %6.0f %6.0f | %s' % ((j['name'] or '')[:7], f[me]['money'] / 1000, f[sp]['money'] / 1000, ' | '.join(cells)))
