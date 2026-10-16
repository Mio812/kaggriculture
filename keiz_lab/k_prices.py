# 逐笔成交台账: 把回放的双席动作流放回 Python 引擎(kaggle_environments 1.32.7, 与 kagsim ENGINE_VERSION 同版),
# 钩住 _commit_unit / _do_hire / _do_buy_land -> 每一笔(步, 席, 品, 价)都记下来. 终钱与回放逐位核对.
# 只读: 不改 dev/ 与 cppsim/.
import os, sys, json, glob, collections
import kaggle_environments
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as K

OUT = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
TEAM = sys.argv[1] if len(sys.argv) > 1 else 'keiz'
EPS = sys.argv[2:]

TRADES = []          # (step, player, op, item, price)
CUR = {'step': 0}
_orig_commit = K._commit_unit
_orig_hire = K._do_hire
_orig_land = K._do_buy_land


def hooked_commit(op, item, price, farm, private, market, shed_capacity=100):
    ok = _orig_commit(op, item, price, farm, private, market, shed_capacity)
    if ok:
        pid = sys._getframe(1).f_locals.get('player_id', -1)
        TRADES.append((CUR['step'], pid, op, item, float(price)))
    return ok


def hooked_hire(farm, private, board_size, mult=1):
    m0 = farm['money']
    _orig_hire(farm, private, board_size, mult)
    if farm['money'] < m0:
        TRADES.append((CUR['step'], CUR['hire_pid'], 'HIRE', 'HAND', m0 - farm['money']))


def hooked_land(farm, board_size):
    m0 = farm['money']
    _orig_land(farm, board_size)
    if farm['money'] < m0:
        TRADES.append((CUR['step'], CUR['hire_pid'], 'BUY_LAND', 'LAND', m0 - farm['money']))


# _do_hire/_do_buy_land 是在 _process_market 里按 player_id 循环调用的, 用 f_locals 拿 player_id
def hooked_hire2(farm, private, board_size, mult=1):
    CUR['hire_pid'] = sys._getframe(1).f_locals.get('player_id', -1)
    return hooked_hire(farm, private, board_size, mult)


def hooked_land2(farm, board_size):
    CUR['hire_pid'] = sys._getframe(1).f_locals.get('player_id', -1)
    return hooked_land(farm, board_size)


K._commit_unit = hooked_commit
K._do_hire = hooked_hire2
K._do_buy_land = hooked_land2


def run(path):
    rep = json.load(open(path, encoding='utf-8'))
    info = rep.get('info') or {}
    names = info.get('TeamNames') or []
    if isinstance(names, str):
        names = eval(names)
    if TEAM not in names:
        return None
    me = names.index(TEAM)
    seed = int(info['seed'])
    steps = rep['steps']
    fin_rep = [steps[-1][0]['observation']['farms'][p]['money'] for p in (0, 1)]
    TRADES.clear()
    CUR['step'] = 0
    ctr = [0, 0]

    def mk(seat):
        def a(obs, cfg=None):
            i = ctr[seat]
            ctr[seat] += 1
            CUR['step'] = i
            j = i + 1
            st = steps[j][seat] if j < len(steps) and isinstance(steps[j][seat], dict) else {}
            act = st.get('action')
            return act if isinstance(act, dict) else {'farmer': ['PASS'], 'hands': [], 'market': []}
        return a

    env = make('kaggriculture', configuration={'seed': seed}, debug=False)
    env.run([mk(0), mk(1)])
    fin_sim = [env.steps[-1][0]['observation']['farms'][p]['money'] for p in (0, 1)]
    exact = all(abs(fin_sim[p] - fin_rep[p]) < 0.5 for p in (0, 1))
    ep = os.path.basename(path).split('.')[0]
    out = {'ep': ep, 'seed': seed, 'me': me, 'names': names, 'exact': exact,
           'final_rep': fin_rep, 'final_sim': fin_sim,
           'trades': [list(t) for t in TRADES]}
    json.dump(out, open(os.path.join(OUT, ep + '_trades.json'), 'w'))
    agg = collections.Counter()
    for st_, pid, op, it, pr in TRADES:
        agg[(pid, op)] += pr
    print('%s exact=%s final rep=%s sim=%s | trades=%d' % (ep, exact, [round(x) for x in fin_rep], [round(x) for x in fin_sim], len(TRADES)))
    for p in (0, 1):
        sell = sum(pr for _s, pid, op, _i, pr in TRADES if pid == p and op == 'SELL')
        spend = sum(pr for _s, pid, op, _i, pr in TRADES if pid == p and op != 'SELL')
        print('   seat%d(%s): sell $%.0f spend $%.0f -> 3000+sell-spend=%.0f (rep %.0f)' % (
            p, names[p], sell, spend, 3000 + sell - spend, fin_rep[p]))
    return out


for e in EPS:
    f = e if e.endswith('.json') else '/mnt/d/kaggle/data/live_gold/%s.json' % e
    run(f)
