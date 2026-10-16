# 参照臂空转率: 在 Python 引擎里跑 vN22a / r5s4 对同两条磁带, 钩 _apply_unit_action. 只读 dev/.
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import grand_arena as GA
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as K
DEV = '/home/mio/kaggriculture/dev'
TAPES = [t for t in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
         if '105472346' in t or '105480369' in t]
CNT = {}
_orig = K._apply_unit_action


def snap(farm, private, idx, pos):
    if pos is None:
        return None
    fx, fy = pos[0], pos[1]
    inv = private['inventories'][idx] if idx < len(private['inventories']) else {}
    return json.dumps([farm['tiles'][fy][fx], dict(inv), dict(private['shed']), dict(private['seeds']), list(pos)],
                      sort_keys=True, default=str)


def hooked(farm, private, idx, action, board_size, day, turns_per_day, shed_capacity=100):
    pid = sys._getframe(1).f_locals.get('i', -1)
    pos = K._farmer_position(farm, idx)
    b = snap(farm, private, idx, pos)
    r = _orig(farm, private, idx, action, board_size, day, turns_per_day, shed_capacity)
    a = snap(farm, private, idx, K._farmer_position(farm, idx))
    op = action[0] if isinstance(action, list) and action else 'NONE'
    c = CNT.setdefault((pid, op), [0, 0])
    c[0] += 1
    if b != a:
        c[1] += 1
    return r


K._apply_unit_action = hooked
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
for lb, f in (('vN22a', 'vN22a.py'), ('r5s4', 'v_r5s4pkg.py')):
    agg = {}
    monies = []
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp
        CNT.clear()
        a = GA.load_agent(os.path.join(DEV, f), 'c')
        T = json.load(open(tp))['tape']
        ctr = [0]

        def opp(obs, cfg=None):
            t = ctr[0]; ctr[0] += 1
            return T[t] if t < len(T) else {'farmer': ['PASS'], 'hands': [], 'market': []}

        def cand(obs, cfg=None):
            return a.agent(obs)

        env = make('kaggriculture', configuration={'seed': json.load(open(tp))['seed']}, debug=False)
        env.run([cand, opp])
        monies.append(env.steps[-1][0]['observation']['farms'][0]['money'])
        for (pid, op), v in CNT.items():
            if pid != 0:
                continue
            k = agg.setdefault(op, [0, 0])
            k[0] += v[0]; k[1] += v[1]
    n = len(TAPES)
    tot = sum(v[0] for v in agg.values()); ok = sum(v[1] for v in agg.values())
    mv = sum(v[0] for k, v in agg.items() if k in MOVES)
    ps = agg.get('PASS', [0, 0])[0]
    ac = tot - mv - ps
    nop = tot - ok
    print('== %s (2 磁带均值, seat 0, Python 引擎) 钱 %.0f' % (lb, st.mean(monies)))
    print('   单位-小时 %.0f | MOVE %.0f (%.1f%%) ACT %.0f (%.1f%%) PASS %.0f (%.1f%%) | 空转合计 %.0f (%.1f%%) 其中非PASS %.0f (%.1f%%)' % (
        tot / n, mv / n, 100 * mv / tot, ac / n, 100 * ac / tot, ps / n, 100 * ps / tot,
        nop / n, 100 * nop / tot, (nop - ps) / n, 100 * (nop - ps) / tot))
    for op, v in sorted(agg.items(), key=lambda kv: -(kv[1][0] - kv[1][1])):
        if op in MOVES or v[0] < 2 * n:
            continue
        print('     %-20s 发出 %6.0f 生效 %6.0f 空转 %5.0f%%' % (op, v[0] / n, v[1] / n, 100 * (v[0] - v[1]) / v[0]))
