# 宽菜单 v2 裸训 BC 的真实行为分布(不做任何逆频加权)。
#   靶子 = 2728-3021 分席位自己的动作分布(从回放直接统计)
#   对照 = vN22a
#   被测 = teach_wide_v2 (vNEA + 四旋钮 + 宽 v2 老师网)
# 全部按【每 1000 个单位-动作】归一, 否则单位数不同没法比。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import numpy as np
import teacher_run as TR
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
KEYS = ['WATER', 'HARVEST', 'CARE', 'FEED', 'COLLECT_FERTILIZER', 'FERTILIZE',
        'PLANT', 'PLACE', 'PICKUP', 'DROP', 'DIG', 'BUILD_PASTURE', 'BUILD_COOP', 'MOVE', 'PASS']


def norm(mix):
    tot = float(sum(mix.values())) or 1.0
    return {k: 1000.0 * mix.get(k, 0) / tot for k in KEYS}


# ---- 靶子: 老师自己 ----
tm = collections.Counter()
for eid, seat, sc, dt in TR.teacher_list(2700)[:12]:
    d = json.load(open(TR.GOLD + '/%d.json' % eid))
    for st in d['steps']:
        a = (st[seat] if len(st) > seat else {}).get('action') or {}
        for op in [a.get('farmer')] + list(a.get('hands') or []):
            if op:
                tm['MOVE' if op[0] in MOVES else op[0]] += 1
T = norm(tm)

# ---- 我方两臂 ----
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:4]
_W4 = {'wide_menu': 1, 'wide_reach': 1, 'wide_admit': 1, 'wide_extra': 1}
_NW = '/mnt/d/kaggle/data/eng_net_teach_W.npz'
ARMS = [('vN22a', DEV + '/vN22a.py', None, {}),
        ('wide_v2_raw', DEV + '/vNEA.py', _NW, dict(_W4)),
        ('wide_v2_logN', DEV + '/vNEA.py', _NW, dict(_W4, mult_fix=1)),
        ('wide_v2_2stage', DEV + '/vNEA.py', _NW, dict(_W4, mult_fix=2))]
R = {}
ECON = {}
for name, path, net, kn in ARMS:
    mix = collections.Counter()
    sells = []
    diffs = []
    for tp in tapes:
        os.environ['TAPE_FILE'] = tp
        if net:
            os.environ['ENG_NET'] = net
        a = GA.load_agent(path, 'c')
        for k, v in kn.items():
            a._P[k] = v
        if net:
            a._P['bc_mode'] = 1
        b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        ns = 0
        for _ in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            act = a.agent(o0)
            for op in [act.get('farmer')] + list(act.get('hands') or []):
                if op:
                    mix['MOVE' if op[0] in MOVES else op[0]] += 1
            for mo in (act.get('market') or []):
                if mo and mo[0] == 'SELL':
                    ns += mo[2] if len(mo) > 2 else 1
            g.step(act, b.agent(o1))
        fb = a._NET_FALLBACKS[0] if (net and hasattr(a, '_NET_FALLBACKS')) else 0
        assert fb == 0, ('退回过规则 argmax', name, fb)
        f = g.observe(0)['farms']
        sells.append(ns)
        diffs.append(f[0]['money'] - f[1]['money'])
    R[name] = norm(mix)
    ECON[name] = (np.mean(diffs), np.mean(sells))

print('每 1000 个单位-动作中的件数(4 条录带均值)。靶子 = 12 个 2993-3021 分席位')
NAMES = [a[0] for a in ARMS]
print(('%-20s %7s' + ' %11s' * len(NAMES)) % (('动作', '老师') + tuple(NAMES)))
for k in KEYS:
    if T[k] < 1 and all(R[n][k] < 1 for n in NAMES):
        continue
    print(('%-20s %7.0f' + ' %11.0f' * len(NAMES)) % ((k, T[k]) + tuple(R[n][k] for n in NAMES)))


def l1(x):
    return sum(abs(x[k] - T[k]) for k in KEYS) / 2000.0


print()
print('%-20s %8s %10s %8s' % ('臂', '与老师TVD', '钱差(4局均)', '卖件'))
for n in NAMES:
    print('%-20s %8.3f %10.0f %8.0f' % (n, l1(R[n]), ECON[n][0], ECON[n][1]))
print('参考: 上一版坏菜单上的 teach_wide 是 PASS=769 WATER=30 CARE=0 FEED=0 只卖 13 件')
