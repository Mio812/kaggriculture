# 真引擎逐笔成交(钩住 _commit_unit): python real_sales.py A.py B.py seed
# 按玩家/品类给出 实际成交件数 与 实际成交金额(逐件结算价之和); 以 farm money 终值校验
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
from kaggle_environments import make
import kaggle_environments.envs.kaggriculture.kaggriculture as K
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
REC = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0]))   # id(private) -> item -> [units, $]
BUYS = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0.0]))
_orig = K._commit_unit
def hooked(op, item, price, farm, private, market, shed_capacity=100):
    ok = _orig(op, item, price, farm, private, market, shed_capacity)
    if ok:
        pid = sys._getframe(1).f_locals.get('player_id', -1)   # 调用方 _process_market 的循环变量(private 对象每步重建, 不能用 id)
        if op == 'SELL': r = REC[pid][item]; r[0] += 1; r[1] += price
        else: r = BUYS[pid][op + ':' + item]; r[0] += 1; r[1] += price
    return ok
K._commit_unit = hooked
env = make('kaggriculture', configuration={'seed': seed})
env.run([os.path.join(GA.DEV, A), os.path.join(GA.DEV, B)])
final = env.state
print('记录到的玩家键:', sorted(REC.keys()))
for p in range(2):
    k = p
    if k not in REC: print('席', p, '无成交记录'); continue
    money = final[p]['observation']['farms'][p]['money'] if 'farms' in final[p]['observation'] else final[0]['observation']['farms'][p]['money']
    rec = REC[k]; tot_u = sum(v[0] for v in rec.values()); tot_d = sum(v[1] for v in rec.values())
    buys = BUYS[k]; spend = sum(v[1] for v in buys.values())
    name = A if p == 0 else B
    print('== %s 席 %d: 成交 %d 件 $%.0f | 买入 $%.0f | 终钱 %.0f (3000+卖−买−雇工 校验: %.0f)' % (name, p, tot_u, tot_d, spend, money, 3000 + tot_d - spend))
    print('   ' + '  '.join('%s %d/$%.0f(均%.0f)' % (it[:5], v[0], v[1], v[1] / max(1, v[0])) for it, v in sorted(rec.items(), key=lambda kv: -kv[1][1])))
    print('   买: ' + '  '.join('%s %d/$%.0f' % (it.replace('BUY_', '')[:12], v[0], v[1]) for it, v in sorted(buys.items(), key=lambda kv: -kv[1][1])))
