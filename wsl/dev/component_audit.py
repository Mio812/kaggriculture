# 底层部件审计: 每类任务的真实成本(动作数+归因走路+单价), PASS成因分解, 分期对照
import sys, importlib.util
from collections import Counter, defaultdict
from kaggle_environments import make

MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}

def audit(agent_path, seed=300001):
    spec = importlib.util.spec_from_file_location('m', agent_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    env = make('kaggriculture', configuration={'seed': seed})
    env.run([agent_path, 'pass'])

    # 每单位的op序列(重放决策)
    unit_seq = defaultdict(list)   # (day_phase, unit_idx) -> [op,...]
    pass_ctx = Counter()
    for si in range(len(env.steps)):
        ob = env.steps[si][0]['observation']
        d = ob['day']
        phase = 'early' if d < 10 else ('mid' if d < 20 else 'late')
        try:
            act = mod.agent(ob)
        except Exception:
            continue
        ops = [act['farmer']] + list(act.get('hands', []))
        # PASS 成因: 有无可做之事
        f = ob['farms'][0]
        avail = {'water': 0, 'feed': 0, 'harvest': 0, 'fert': 0}
        for row in f['tiles']:
            for t in row:
                if isinstance(t, dict):
                    if t.get('kind') == 'PLANT':
                        if not t.get('watered_today'): avail['water'] += 1
                        if t.get('yield_units', 0) > 0: avail['harvest'] += 1
                    elif t.get('animal'):
                        if not t.get('fed_today'): avail['feed'] += 1
                        if t.get('fertilizer_available'): avail['fert'] += 1
                        if t.get('yield_units', 0) > 0: avail['harvest'] += 1
        for ui, op in enumerate(ops):
            o = op[0] if op else 'PASS'
            unit_seq[(phase, ui)].append(o)
            if o == 'PASS':
                k = 'PASS_有活可干' if any(avail.values()) else 'PASS_真无事'
                pass_ctx[(phase, k)] += 1

    # 走路归因: 连续 MOVE 段记到其后的第一个非移动动作
    cost = defaultdict(lambda: [0, 0])   # (phase, action) -> [walks, acts]
    for (phase, ui), seq in unit_seq.items():
        walk = 0
        for o in seq:
            if o in MOVES:
                walk += 1
            else:
                if o != 'PASS':
                    cost[(phase, o)][0] += walk
                    cost[(phase, o)][1] += 1
                walk = 0
    return cost, pass_ctx, env.state[0]['reward']

path = sys.argv[1] if len(sys.argv) > 1 else 'v11.py'
cost, pass_ctx, final = audit(path)
print('====', path, '终局', final)
print('%-6s %-14s %6s %8s %10s' % ('阶段', '动作', '次数', '归因走路', '步/次(单价)'))
for phase in ('early', 'mid', 'late'):
    for (ph, act), (w, n) in sorted(cost.items(), key=lambda kv: -kv[1][1]):
        if ph != phase or n < 5: continue
        print('%-6s %-14s %6d %8d %10.1f' % (ph, act, n, w, w / n))
print()
print('PASS 分解:', dict(pass_ctx))
