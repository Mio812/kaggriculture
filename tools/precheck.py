# 提交前自检(PTCG 四层审计法): 隔离冒烟/双席/异常/延迟/确定性/边界
# 用法: python precheck.py agent.py
import sys, os, time, shutil, importlib.util, traceback
from kaggle_environments import make

DEV = '/home/mio/kaggriculture/dev'
cand = sys.argv[1]
tmp = '/tmp/precheck_iso'
shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
iso = os.path.join(tmp, 'submission.py')
shutil.copy(os.path.join(DEV, cand), iso)
print('==== 自检 %s ====' % cand)

# 1) 隔离冒烟: 干净目录, 双席位, 多种子, 多对手
ok = True
for seed in (11, 22222, 987654):
    for order in (0, 1):
        for opp in ('random', 'pass'):
            pair = [iso, opp] if order == 0 else [opp, iso]
            env = make('kaggriculture', configuration={'seed': seed})
            env.run(pair)
            st = [s['status'] for s in env.state]
            rw = env.state[order]['reward']
            good = all(s == 'DONE' for s in st) and len(env.steps) == 720 and (rw or 0) > 3000
            if not good:
                ok = False
                print('  ✗ seed%d 席%d vs %s: 步%d 状态%s 我方$%s' % (seed, order, opp, len(env.steps), st, rw))
print('1) 隔离冒烟(3种子x双席x2对手=12局):', 'PASS' if ok else 'FAIL')

# 2) 异常+延迟扫描: 逐步调用 agent, 统计异常与单步耗时
spec = importlib.util.spec_from_file_location('m', iso)
mod = importlib.util.module_from_spec(spec)
t0 = time.time(); spec.loader.exec_module(mod); t_load = time.time() - t0
env = make('kaggriculture', configuration={'seed': 424242})
env.run([iso, 'random'])
lat = []; exc = 0
for si in range(len(env.steps)):
    ob = env.steps[si][0]['observation']
    t0 = time.time()
    try:
        a = mod.agent(ob)
        assert isinstance(a, dict) and 'farmer' in a
    except Exception:
        exc += 1
        if exc == 1: traceback.print_exc()
    lat.append(time.time() - t0)
lat.sort()
print('2) 异常: %d/720 | 加载%.2fs 单步max %.1fms p99 %.1fms (actTimeout=1s)' % (
    exc, t_load, lat[-1] * 1000, lat[int(len(lat) * 0.99)] * 1000))

# 3) 确定性: 同种子两跑奖励一致
r = []
for _ in range(2):
    env = make('kaggriculture', configuration={'seed': 77777})
    env.run([iso, 'pass'])
    r.append(env.state[0]['reward'])
print('3) 确定性: %s (%s)' % ('PASS' if r[0] == r[1] else 'FAIL', r))

# 4) 边界观测: 空手/终步/LOCKED格 人工喂
ob_end = env.steps[-1][0]['observation']
try:
    mod.agent(ob_end)
    import copy
    ob2 = copy.deepcopy(ob_end)
    ob2['farms'][0]['hands'] = []
    mod.agent(ob2)
    ob3 = copy.deepcopy(ob_end)
    ob3['day'], ob3['hour'] = 29, 23
    mod.agent(ob3)
    print('4) 边界观测(终步/空手/29d23h): PASS')
except Exception as e:
    print('4) 边界观测: FAIL %r' % e)
