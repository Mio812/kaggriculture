# 把网络 agent 放上标定过的 68 局尺子(与 infra/versions.py 同一把尺、同一批局、同席位)。
#   臂: vN22a(基线, 规则 argmax)
#       clone_A/clone_B = 克隆 vN22a 的 49/283 维网(vNE5/vNE4, 结构完全相同, 唯一差别是全局特征宽度)
#       teach_A/teach_B = 克隆 2728-3021 分席位的 49/283 维网
#   判据: 对 vN22a 的【配对钱差】, MDE = 4,372(2.8xSE)。
# ⛔ 每局回收 _NET_FALLBACKS: 只要打分退回过规则 argmax 就整臂作废 —— 0907 那两行假分就是这么来的。
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
NET = '/mnt/d/kaggle/data'

ARMS = [
    ('vN22a',      DEV + '/vN22a.py', None, {}),
    ('wide_rulesA', DEV + '/vNEA.py', None, {'wide_menu': 1}),   # 修法 A 后: 只放开菜单, 仍用原规则 argmax
]
def games():
    A = sorted(glob.glob(OURBAND + '/*.json'))
    B = [f for f in sorted(glob.glob(NEWPOOL + '/*.json')) if '765581' not in os.path.basename(f)]
    return [(f, s, 1) for f in A for s in (0, 1)] + [(f, s, 0) for f in B for s in (0, 1)]


def _w(args):
    path, net, knobs, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    if net:
        os.environ['ENG_NET'] = net
    a = GA.load_agent(path, 'c')
    for _k, _v in (knobs or {}).items():
        a._P[_k] = _v
    if net:
        a._P['bc_mode'] = 1
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(a.agent(o0), b.agent(o1))
        else:
            g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    fb = a._NET_FALLBACKS[0] if (net and hasattr(a, '_NET_FALLBACKS')) else 0
    return (me - op, fb)


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = games()
    n = len(G)
    seen = np.array([g[2] for g in G], dtype=bool)      # 录带是否进过训练采集(ourband 23 条全进过)
    R = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))
    MDE = R['mde_80pct']
    print('尺子 n=%d 局 (ourband x2席 %d 局[训练见过] + 非r5新池 x2席 %d 局[没见过]), SE≈%.0f, **MDE=%.0f**'
          % (n, int(seen.sum()), int((~seen).sum()), R['se'], MDE), flush=True)
    print('%-9s %9s %8s %8s   %-34s %s' % ('臂', '钱差均', '胜/68', '胜率', 'vs vN22a 配对(MDE 4372)', '见过/没见过'))
    res = {}
    base = None
    for name, path, net, knobs in ARMS:
        t0 = time.time()
        with Pool(procs) as P:
            out = P.map(_w, [(path, net, knobs, tp, s) for tp, s, _ in G])
        d = np.array([o[0] for o in out], dtype=np.float64)
        fb = sum(o[1] for o in out)
        if fb:
            print('%-9s ⛔ 打分退回规则 argmax %d 次 -> 整臂作废(不是空结果, 是坏仪器)' % (name, fb), flush=True)
            continue
        res[name] = list(d)
        if name == 'vN22a':
            base = d
        pair = ''
        split = ''
        if base is not None and name != 'vN22a':
            dd = d - base
            se = dd.std(ddof=1) / np.sqrt(n)
            sig = abs(dd.mean()) / se if se else 0
            gate = '过闸' if dd.mean() > MDE else ('**反向过闸**' if dd.mean() < -MDE else '未过 MDE')
            pair = '%+8.0f ± %-5.0f (%.2fσ) %s' % (dd.mean(), se, sig, gate)
            split = '%+.0f / %+.0f' % (dd[seen].mean(), dd[~seen].mean())
        print('%-9s %+9.0f %5d/%d %7.1f%%   %-34s %s  [%.0fs]' % (
            name, d.mean(), int((d > 0).sum()), n, 100 * (d > 0).mean(),
            pair, split, time.time() - t0), flush=True)
    json.dump(res, open('/mnt/d/kaggle/data/index/ruler_net_0907.json', 'w'))
    print('-> /mnt/d/kaggle/data/index/ruler_net_0907.json')
