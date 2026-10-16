# 一次一个变量: 把「宽菜单」四个旋钮做成累加梯, 找出到底哪一个把 wide_rules 打到 -22,639。
# 全部用【原规则 argmax】(不装网络), 所以这是纯粹的菜单/门槛效应。
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import ruler_net as RN

DEV = '/home/mio/kaggriculture/dev'
ARMS = [
    ('vN22a',      DEV + '/vN22a.py', {}),
    ('menu',       DEV + '/vNEA.py',  {'wide_menu': 1}),
    ('menu+reach', DEV + '/vNEA.py',  {'wide_menu': 1, 'wide_reach': 1}),
    ('menu+admit', DEV + '/vNEA.py',  {'wide_menu': 1, 'wide_admit': 1}),
    ('menu+extra', DEV + '/vNEA.py',  {'wide_menu': 1, 'wide_extra': 1}),
    ('全开',        DEV + '/vNEA.py',  {'wide_menu': 1, 'wide_reach': 1, 'wide_admit': 1, 'wide_extra': 1}),
]

if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = RN.games()
    n = len(G)
    MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
    print('尺子 n=%d, MDE=%.0f。全部用原规则 argmax(不装网络) -> 纯菜单效应' % (n, MDE), flush=True)
    print('%-11s %9s %8s %8s   %s' % ('臂', '钱差均', '胜/68', '胜率', 'vs vN22a 配对'))
    base = None
    res = {}
    for name, path, kn in ARMS:
        t0 = time.time()
        with Pool(procs) as P:
            out = P.map(RN._w, [(path, None, kn, tp, s) for tp, s, _ in G])
        d = np.array([o[0] for o in out], dtype=np.float64)
        res[name] = list(d)
        if base is None:
            base = d
        pair = ''
        if name != 'vN22a':
            dd = d - base
            se = dd.std(ddof=1) / np.sqrt(n)
            sig = abs(dd.mean()) / se if se else 0
            gate = '过闸' if dd.mean() > MDE else ('**反向过闸**' if dd.mean() < -MDE else '未过 MDE(= 无害)')
            pair = '%+8.0f ± %-5.0f (%.2fσ) %s' % (dd.mean(), se, sig, gate)
        print('%-11s %+9.0f %5d/%d %7.1f%%   %s  [%.0fs]' % (
            name, d.mean(), int((d > 0).sum()), n, 100 * (d > 0).mean(), pair, time.time() - t0), flush=True)
    json.dump(res, open('/mnt/d/kaggle/data/index/knob_ladder_0907.json', 'w'))
