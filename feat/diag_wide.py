# 宽菜单崩在哪: 同一局同一录带, 逐臂动作分布 + 经济量。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
NET = '/mnt/d/kaggle/data'
tp = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[0]
os.environ['TAPE_FILE'] = tp
ARMS = [('vN22a', DEV + '/vN22a.py', None, {}),
        ('wide_rules', DEV + '/vNEA.py', None, {'wide_menu': 1}),
        ('teach_narr', DEV + '/vNE4.py', NET + '/eng_net_teach_B.npz', {}),
        ('teach_wide', DEV + '/vNEA.py', NET + '/eng_net_teach_W.npz', {'wide_menu': 1})]
print('%-11s %8s %7s %7s %7s %7s %7s %7s %7s  %s' % (
    '臂', '钱差', '卖件', 'PASS', 'WATER', 'HARV', 'PLANT', 'CARE', 'FEED', '前4动作'))
for name, path, net, kn in ARMS:
    if net:
        os.environ['ENG_NET'] = net
    a = GA.load_agent(path, 'c')
    for k, v in kn.items():
        a._P[k] = v
    if net:
        a._P['bc_mode'] = 1
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    mix = collections.Counter()
    nsell = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op:
                mix[op[0]] += 1
        for mo in (act.get('market') or []):
            if mo and mo[0] == 'SELL':
                nsell += mo[2] if len(mo) > 2 else 1
        g.step(act, b.agent(o1))
    f = g.observe(0)['farms']
    fb = a._NET_FALLBACKS[0] if (net and hasattr(a, '_NET_FALLBACKS')) else 0
    assert fb == 0, ('退回过规则 argmax', name, fb)
    print('%-11s %+8.0f %7d %7d %7d %7d %7d %7d %7d  %s' % (
        name, f[0]['money'] - f[1]['money'], nsell, mix.get('PASS', 0), mix.get('WATER', 0),
        mix.get('HARVEST', 0), mix.get('PLANT', 0), mix.get('CARE', 0), mix.get('FEED', 0),
        ' '.join('%s=%d' % kv for kv in mix.most_common(4))))
