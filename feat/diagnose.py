# 1) 臂间配对统计(283 维 vs 49 维在【线上】到底差多少)
# 2) 老师臂为什么崩: 同一局比动作分布 / 关键经济量
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
R = json.load(open('/mnt/d/kaggle/data/index/ruler_net_0907.json'))
MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
n = len(R['vN22a'])


def pair(a, b):
    d = np.array(R[b]) - np.array(R[a])
    se = d.std(ddof=1) / np.sqrt(n)
    return d.mean(), se, abs(d.mean()) / se, int((d > 0).sum())


print('=== 线上配对(n=68, MDE=%d) ===' % MDE)
for a, b, lab in (('clone_A', 'clone_B', '克隆臂: 283维 - 49维'),
                  ('teach_A', 'teach_B', '老师臂: 283维 - 49维'),
                  ('clone_B', 'teach_B', '283维: 老师标签 - vN22a标签')):
    m, se, s, w = pair(a, b)
    print('  %-26s %+8.0f ± %-5.0f (%.2fσ)  赢 %d/%d   %s'
          % (lab, m, se, s, w, n, '过 MDE' if abs(m) > MDE else '未过 MDE'))
print('  离线 top-1 对照: 克隆 +1.22pp(t=4.51) / 老师 +4.16pp(t=3.58)')

print()
print('=== 老师臂崩在哪(同一局同一录带, 逐臂动作分布与经济量) ===')
tp = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[0]
os.environ['TAPE_FILE'] = tp
ARMS = [('vN22a', DEV + '/vN22a.py', None),
        ('clone_B', DEV + '/vNE4.py', '/mnt/d/kaggle/data/eng_net_clone_B.npz'),
        ('teach_B', DEV + '/vNE4.py', '/mnt/d/kaggle/data/eng_net_teach_B.npz')]
print('%-9s %8s %8s %7s %7s %7s %7s %7s  %s' % (
    '臂', '钱', '钱差', '卖单', '雇工', '种植', '浇水', '收获', '前5动作'))
for name, path, net in ARMS:
    if net:
        os.environ['ENG_NET'] = net
    a = GA.load_agent(path, 'c')
    if net:
        a._P['bc_mode'] = 1
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    mix = collections.Counter()
    nsell = nhire = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0)
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op:
                mix[op[0]] += 1
        for mo in (act.get('market') or []):
            if mo and mo[0] == 'SELL':
                nsell += mo[2] if len(mo) > 2 else 1
            if mo and mo[0] == 'HIRE':
                nhire += 1
        g.step(act, b.agent(o1))
    f = g.observe(0)['farms']
    fb = a._NET_FALLBACKS[0] if (net and hasattr(a, '_NET_FALLBACKS')) else 0
    assert fb == 0, ('打分退回过规则 argmax', name, fb)
    print('%-9s %8.0f %+8.0f %7d %7d %7d %7d %7d  %s' % (
        name, f[0]['money'], f[0]['money'] - f[1]['money'], nsell, nhire,
        mix.get('PLANT', 0), mix.get('WATER', 0), mix.get('HARVEST', 0),
        ' '.join('%s=%d' % kv for kv in mix.most_common(5))))
