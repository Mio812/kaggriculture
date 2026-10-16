# 空转审计: 钩住 _apply_unit_action, 逐个单位动作比对「执行前/后」状态, 判定这一小时是否真的改变了世界.
# 引擎: 非法/无效动作是静默 no-op (源码 313 行注释). 站位/格子/背包/仓/种子/位置 任一变化 = 有效.
import os, sys, json, collections
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as K

OUT = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
TEAM = sys.argv[1] if len(sys.argv) > 1 else 'keiz'
EPS = sys.argv[2:]
CNT = {}
CUR = {'pid': -1}
_orig = K._apply_unit_action


def snap(farm, private, idx, pos):
    if pos is None:
        return None
    fx, fy = pos[0], pos[1]
    inv = private['inventories'][idx] if idx < len(private['inventories']) else {}
    return json.dumps([farm['tiles'][fy][fx], dict(inv), dict(private['shed']), dict(private['seeds']), list(pos)], sort_keys=True, default=str)


def hooked(farm, private, idx, action, board_size, day, turns_per_day, shed_capacity=100):
    pid = sys._getframe(1).f_locals.get('i', -1)
    pos = K._farmer_position(farm, idx)
    b = snap(farm, private, idx, pos)
    r = _orig(farm, private, idx, action, board_size, day, turns_per_day, shed_capacity)
    pos2 = K._farmer_position(farm, idx)
    a = snap(farm, private, idx, pos2)
    op = action[0] if isinstance(action, list) and action else 'NONE'
    key = (pid, op)
    c = CNT.setdefault(key, [0, 0])
    c[0] += 1
    if b != a or (pos is not None and pos2 is not None and list(pos) != list(pos2)):
        c[1] += 1
    return r


K._apply_unit_action = hooked

for e in EPS:
    f = e if e.endswith('.json') else '/mnt/d/kaggle/data/live_gold/%s.json' % e
    rep = json.load(open(f, encoding='utf-8'))
    names = rep['info']['TeamNames']
    me = names.index(TEAM)
    seed = int(rep['info']['seed'])
    steps = rep['steps']
    CNT.clear()
    ctr = [0, 0]

    def mk(seat):
        def a(obs, cfg=None):
            i = ctr[seat]
            ctr[seat] += 1
            j = i + 1
            st = steps[j][seat] if j < len(steps) and isinstance(steps[j][seat], dict) else {}
            act = st.get('action')
            return act if isinstance(act, dict) else {'farmer': ['PASS'], 'hands': [], 'market': []}
        return a

    env = make('kaggriculture', configuration={'seed': seed}, debug=False)
    env.run([mk(0), mk(1)])
    fin = [env.steps[-1][0]['observation']['farms'][p]['money'] for p in (0, 1)]
    rf = [steps[-1][0]['observation']['farms'][p]['money'] for p in (0, 1)]
    ep = os.path.basename(f).split('.')[0]
    out = {'ep': ep, 'me': me, 'exact': all(abs(fin[p] - rf[p]) < .5 for p in (0, 1)),
           'cnt': {'%d|%s' % (k[0], k[1]): v for k, v in CNT.items()}}
    json.dump(out, open(os.path.join(OUT, ep + '_noop.json'), 'w'))
    print(ep, 'exact', out['exact'], 'me', me)
