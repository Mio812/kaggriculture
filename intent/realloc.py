# 产能置换: 把流向草莓的 1,645 工时硬路由给小麦, 上 68 局尺子。
#
# 第一性依据(intent/RESULT_0909e.md, 全部实测, 不参照对手):
#   全周期含移动: WHEAT 14.5 h/周期(0.221 件/工时) vs STRAWBERRY 45.7 h(0.139 件/工时)
#   草莓一辈子只产 4 次(引擎 L801 第 max_yield 次产出后主动判死)
#   物理上限: 纯麦 516 次种植 / 纯莓 163 次 => LP 的 363 次只在以麦为主时成立
#   当前 1,645 h 换 36 个草莓周期; 同样小时买 113 个小麦周期
#
# 单调梯(草莓上限下调, 小麦上限同步上抬吸收释放的 room —— 这两个是同一次置换的两半):
#   ⚠️ 台账已知 wheat_cap 从不绑定(room 先绑定), 所以必须同时切草莓才有效。
# 同时报各臂 MOVE 工时, 检验 USER 的副预测: 连片小麦会把 1.57 的移动摊销【压低】而非拉高。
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
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')

ARMS = [
    ('vN22a 基线',        {}),
    ('边际均衡 m=0.8',   {'mre_plan': 1, 'mre_margin': 0.8}),
    ('边际均衡 m=1.0',   {'mre_plan': 1, 'mre_margin': 1.0}),
    ('边际均衡 m=1.3',   {'mre_plan': 1, 'mre_margin': 1.3}),
]
def games():
    A = sorted(glob.glob(OURBAND + '/*.json'))
    B = [f for f in sorted(glob.glob(NEWPOOL + '/*.json')) if '765581' not in os.path.basename(f)]
    return [(f, s) for f in A for s in (0, 1)] + [(f, s) for f in B for s in (0, 1)]


def _w(args):
    kn, tp, seat = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vNH2.py', 'c')
    for k, v in (kn or {}).items():
        if k in a._V:
            a._V[k] = v
        elif k in a._P:
            a._P[k] = v
        else:
            raise KeyError('旋钮 %r 不在 _V/_P' % k)
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    nmove = nplant = nprod = 0
    sold = collections.Counter()
    st_tiles = wh_tiles = nday = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if o0['hour'] == 12:
            s = w = 0
            for row in o0['farms'][seat]['tiles']:
                for t in row:
                    if isinstance(t, dict) and t.get('kind') == 'PLANT':
                        if t.get('crop') == 'STRAWBERRY':
                            s += 1
                        elif t.get('crop') == 'WHEAT':
                            w += 1
            st_tiles += s; wh_tiles += w; nday += 1
        act = a.agent(o0) if seat == 0 else a.agent(o1)
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if not op:
                continue
            if op[0] in MOVES:
                nmove += 1
            elif op[0] == 'PASS':
                pass
            else:
                nprod += 1
                if op[0] == 'PLANT':
                    nplant += 1
        for mo in (act.get('market') or []):
            if mo and len(mo) > 2 and mo[0] == 'SELL' and isinstance(mo[1], str):
                sold[mo[1]] += int(mo[2])
        if seat == 0:
            g.step(act, b.agent(o1))
        else:
            g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    tot = sum(v for k, v in sold.items() if k != 'FERTILIZER')
    return (me - op, nmove, nplant, nprod, tot, sold['WHEAT'], sold['STRAWBERRY'],
            st_tiles / max(1, nday), wh_tiles / max(1, nday))


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    G = games()
    n = len(G)
    MDE = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))['mde_80pct']
    print('尺子 n=%d, **MDE=%.0f**。第一性依据: 小麦 14.5 h/周期 vs 草莓 45.7 h/周期' % (n, MDE), flush=True)
    print('%-20s %9s %7s %6s %6s %6s %6s %7s %7s   %s'
          % ('臂', '钱差均', '胜/68', '莓格', '麦格', '种植', '卖麦', '卖莓', '摊销', 'vs 基线'))
    base = None
    for name, kn in ARMS:
        t0 = time.time()
        with Pool(procs) as P:
            r = P.map(_w, [(kn, tp, s) for tp, s in G])
        d = np.array([x[0] for x in r], dtype=np.float64)
        mv = np.mean([x[1] for x in r]); pl = np.mean([x[2] for x in r]); pr = np.mean([x[3] for x in r])
        tot = np.mean([x[4] for x in r]); wh = np.mean([x[5] for x in r]); stw = np.mean([x[6] for x in r])
        stt = np.mean([x[7] for x in r]); wht = np.mean([x[8] for x in r])
        if base is None:
            base = d
        pair = ''
        if name != ARMS[0][0]:
            dd = d - base
            se = dd.std(ddof=1) / np.sqrt(n)
            g_ = '**过闸**' if dd.mean() > MDE else ('**反向过闸**' if dd.mean() < -MDE else '未过 MDE')
            pair = '%+8.0f ± %-5.0f (%.2fσ) %s' % (dd.mean(), se, abs(dd.mean()) / se, g_)
        print('%-20s %+9.0f %5d/%d %6.1f %6.1f %6.0f %6.0f %7.0f %7.2f   %s  [%.0fs]'
              % (name, d.mean(), int((d > 0).sum()), n, stt, wht, pl, wh, stw, mv / max(1, pr),
                 pair, time.time() - t0), flush=True)
    print('  (摊销 = MOVE / 生产动作;基线 1.57。USER 副预测: 连片小麦会把它压低)')
