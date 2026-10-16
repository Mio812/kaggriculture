# 跨进程对决(0904): 两个原生 agent 各自独占一个 Python 进程, 避免 .so 导出符号(kag_submission_act 等)在同进程互相覆盖
# 用法: python duel_proc.py A.py B.py [seeds=8] [seed0=2510000]  (A 先坐 0 席再坐 1 席)
import sys, os, json, subprocess, statistics
sys.path.insert(0, '/home/mio/kaggriculture/tools')
WORKER = r'''
import sys, json, importlib.util, os
p = sys.argv[1]
spec = importlib.util.spec_from_file_location('duel_agent', p); m = importlib.util.module_from_spec(spec); sys.modules['duel_agent'] = m; spec.loader.exec_module(m)
for line in sys.stdin:
    line = line.strip()
    if not line or line == 'BYE': break
    obs = json.loads(line)
    try: a = m.agent(obs, None)
    except Exception as e: a = {'farmer': ['PASS'], 'hands': [], 'market': []}
    sys.stdout.write(json.dumps(a) + chr(10)); sys.stdout.flush()
'''
def run_game(pa, pb, seed):
    import kagsim
    kagsim.set_fixed_shops(True)
    wpath = '/tmp/duel_worker.py'
    open(wpath, 'w').write(WORKER)
    py = sys.executable
    procs = [subprocess.Popen([py, wpath, p], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1) for p in (pa, pb)]
    g = kagsim.Game(seed)
    try:
        for _ in range(719):
            acts = []
            for i, pr in enumerate(procs):
                pr.stdin.write(json.dumps(g.observe(i)) + '\n'); pr.stdin.flush()
                acts.append(json.loads(pr.stdout.readline()))
            g.step(acts[0], acts[1])
        f = g.observe(0)['farms']
        return f[0]['money'], f[1]['money']
    finally:
        for pr in procs:
            try: pr.stdin.write('BYE\n'); pr.stdin.flush(); pr.wait(timeout=5)
            except Exception: pr.kill()
A, B = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 8; S0 = int(sys.argv[4]) if len(sys.argv) > 4 else 2510000
DEV = '/home/mio/kaggriculture/dev'
wa = wb = 0; ma = []; mb = []
for k in range(N):
    seed = S0 + 10000 * k
    for seat in (0, 1):
        pa = os.path.join(DEV, A if seat == 0 else B); pb = os.path.join(DEV, B if seat == 0 else A)
        m0, m1 = run_game(pa, pb, seed)
        amoney, bmoney = (m0, m1) if seat == 0 else (m1, m0)
        ma.append(amoney); mb.append(bmoney); wa += amoney > bmoney; wb += bmoney > amoney
n = 2 * N
print('%s vs %s  %d 局(跨进程): A 胜 %d, B 胜 %d, 平 %d | A 均钱 %.0f, B 均钱 %.0f' % (A, B, n, wa, wb, n - wa - wb, statistics.mean(ma), statistics.mean(mb)))
