# 早期逐日真账: python early_ledger.py A.py B.py seed [d_to]  —— 真引擎钩 _commit_unit, 按天按席: 卖出件/$, 买入 $, 动物数, 收肥次数, 日终钱
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as K
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]); D_TO = int(sys.argv[4]) if len(sys.argv) > 4 else 12
CUR = {'day': 0}
SOLD = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0]))   # (pid, day) -> item -> [u, $]
SPENT = collections.defaultdict(lambda: collections.defaultdict(float))              # (pid, day) -> category -> $
_orig = K._commit_unit
def hooked(op, item, price, farm, private, market, shed_capacity=100):
    ok = _orig(op, item, price, farm, private, market, shed_capacity)
    if ok:
        pid = sys._getframe(1).f_locals.get('player_id', -1)
        if op == 'SELL': r = SOLD[(pid, CUR['day'])][item]; r[0] += 1; r[1] += price
        else: SPENT[(pid, CUR['day'])][{'BUY_PRODUCT': '饲', 'BUY_SEED': '种', 'BUY_ANIMAL': '畜'}.get(op, op)] += price
    return ok
K._commit_unit = hooked
_orig_hire = getattr(K, '_hire_cost', None)
env = make('kaggriculture', configuration={'seed': seed})
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
env.reset()
coll = collections.Counter(); anim = {}
AB = {'STRAWBERRY': 'ST', 'MILK': 'MI', 'WOOL': 'WO', 'EGG': 'EG', 'MELON': 'ME', 'FERTILIZER': 'FE', 'WHEAT': 'WH'}
while not env.done:
    obs0 = env.state[0]['observation']; obs1 = env.state[1]['observation']
    step = obs0['step']; CUR['day'] = step // 24
    act0 = a.agent(obs0); act1 = b.agent(obs1)
    for pid, act, o in ((0, act0, obs0), (1, act1, obs1)):
        for ac in [act.get('farmer')] + list(act.get('hands', [])):
            if ac and ac[0] == 'COLLECT_FERTILIZER': coll[(pid, CUR['day'])] += 1
            if ac and ac[0] == 'HIRE': pass
        for m in act.get('market', []):
            if m and m[0] == 'HIRE': SPENT[(pid, CUR['day'])]['工'] += 0  # 雇工费从钱差里算
        if step % 24 == 12:
            f = o['farms'][pid]; n = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
            anim[(pid, CUR['day'])] = (n, len(f['hands']) + 1)
    env.step([act0, act1])
    if step % 24 == 23:
        for pid in (0, 1):
            money = env.state[0]['observation']['farms'][pid]['money']
            SPENT[(pid, CUR['day'])]['终钱'] = money
print('day | %s || %s   [收: 件/$实际成交; 支: 畜/种/饲 $; 畜数/单位数; 收肥次]' % (A, B))
for d in range(0, D_TO + 1):
    row = []
    for pid in (0, 1):
        s = SOLD[(pid, d)]; sp = SPENT[(pid, d)]
        rev = ' '.join('%s%d/%.0f' % (AB.get(k, k[:2]), v[0], v[1]) for k, v in sorted(s.items(), key=lambda kv: -kv[1][1]))
        spend = ' '.join('%s%.0f' % (k, v) for k, v in sp.items() if k != '终钱' and v)
        n, u = anim.get((pid, d), (0, 0))
        row.append('$%5.0f 收[%s] 支[%s] 畜%d 单位%d 收肥%d' % (sp.get('终钱', 0), rev, spend, n, u, coll[(pid, d)]))
    print('%3d | %s\n    || %s' % (d, row[0], row[1]))
