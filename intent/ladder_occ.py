# 物理占用率修法上 68 局尺子。一次一个变量的累加梯 + 占用率账(空地/杂草/种植次数)。
#   判据: 对 vN22a 的配对钱差, MDE = 4,372
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'

ARMS = [
    ('vN22a(drop_k=0.147)', DEV + '/vN22a.py', {}),
    ('drop_k=0.05',         DEV + '/vN22a.py', {'drop_k': 0.05}),
    ('drop_k=0.0',          DEV + '/vN22a.py', {'drop_k': 0.0}),
    ('drop_k=0 + 只保安全网', DEV + '/vN22a.py', {'drop_k': 0.0, 'drop_full_n': 30}),
]
def games():
    A = sorted(glob.glob(OURBAND + '/*.json'))
    B = [f for f in sorted(glob.glob(NEWPOOL + '/*.json')) if '765581' not in os.path.basename(f)]
    return [(f, s) for f in A for s in (0, 1)] + [(f, s) for f in B for s in (0, 1)]


def _w(args):
    path, kn, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    # ⛔ 0909 教训: drop_k / walk / stick 等在 _V(估值字典), 不在 _P(旋钮字典)。
    #    只写 _P 会静默无效 -> 打出与基线逐字节相同的假分。按键自动路由, 且断言键存在。
    for k, v in (kn or {}).items():
        if k in a._V:
            a._V[k] = v
        elif k in a._P:
            a._P[k] = v
        else:
            raise KeyError('旋钮 %r 在 _V 和 _P 里都不存在' % k)
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    freeacc = weedacc = nday = 0
    planted = 0
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if o0['hour'] == 12:                      # 每天中午量一次占用率
            f = w = 0
            for row in o0['farms'][seat]['tiles']:
                for t in row:
                    if t is None:
                        f += 1
                    elif isinstance(t, dict) and t.get('kind') == 'WEED':
                        w += 1
            freeacc += f; weedacc += w; nday += 1
        act = a.agent(o0) if seat == 0 else a.agent(o1)
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op and op[0] == 'PLANT':
                planted += 1
        if seat == 0:
            g.step(act, b.agent(o1))
        else:
            g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return (me - op, freeacc / max(1, nday), weedacc / max(1, nday), planted)


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = games()
    n = len(G)
    MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
    print('尺子 n=%d, **MDE=%.0f**。靶子: 顶尖空地 d12-20 ≈ 1-3 格、杂草 ≈ 1 格、种植 237 次' % (n, MDE), flush=True)
    print('%-12s %9s %8s %8s %8s %8s   %s' % ('臂', '钱差均', '胜/68', '均空地', '均杂草', '种植', 'vs vN22a 配对'))
    base = None
    res = {}
    for name, path, kn in ARMS:
        t0 = time.time()
        with Pool(procs) as P:
            out = P.map(_w, [(path, kn, tp, s) for tp, s in G])
        d = np.array([o[0] for o in out], dtype=np.float64)
        fr = np.mean([o[1] for o in out]); wd = np.mean([o[2] for o in out]); pl = np.mean([o[3] for o in out])
        res[name] = list(d)
        if base is None:
            base = d
        pair = ''
        if name != 'vN22a':
            dd = d - base
            se = dd.std(ddof=1) / np.sqrt(n)
            sig = abs(dd.mean()) / se if se else 0
            gate = '**过闸**' if dd.mean() > MDE else ('**反向过闸**' if dd.mean() < -MDE else '未过 MDE')
            pair = '%+8.0f ± %-5.0f (%.2fσ) %s' % (dd.mean(), se, sig, gate)
        print('%-12s %+9.0f %5d/%d %8.1f %8.1f %8.0f   %s  [%.0fs]' % (
            name, d.mean(), int((d > 0).sum()), n, fr, wd, pl, pair, time.time() - t0), flush=True)
    json.dump(res, open('/mnt/d/kaggle/data/index/occ_ladder_0908.json', 'w'))
