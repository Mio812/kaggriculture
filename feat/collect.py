# 配对采集: 同一批 (seed, 录带, 席位) 上跑两个 dumper, 只差全局特征块。
#   arm A = vNB5_bc  (49 维 vN22a 派生全局)   <- 复现基线, 不信记忆里的 57.35%
#   arm B = vNE2_bc  (283 维引擎派生全局)
# BC_RATE=1.0 => 每个决策都落盘 => 两臂行与行严格对齐(转 npz 后断言 y/off 完全一致)。
#
# ⚠️ 菜单构造(0907 实测后重写): 真候选集 中位 185 / 均值 306 / max 1538。
#    旧的「取前 64 个」把 72.5% 的行截断, 且【真标签有 50.07% 落在 64 之外】被强行塞进 63 号槽
#    => 那是伪造的菜单, 两臂都会被它污染。现在:
#      train 模式: 真候选 + 从【全集】均匀抽 NEG 个干扰项(按 (局号,行号) 播种 => 两臂抽到同一批)
#      valid 模式: 候选【一个不删】(上限 CAPV), 按 STRIDE 抽行 => 得到诚实的全集 top-1
#   用法: python collect.py <arm: A|B> <n_games> [procs] [mode: train|valid]
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
OUT = '/home/mio/kaggriculture/bcdata'          # ext4, 不放 DrvFs
ARMS = {'A': DEV + '/vNB5_bc.py', 'B': DEV + '/vNE2_bc.py'}

KINDS = ['WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT', 'COLLECT_FERTILIZER',
         'FERTILIZE', 'DIG', 'BUILD', 'PLACE', 'plant', 'place', 'pickup', 'pickup_animal',
         'drop', 'MOVE', 'BUY_PRODUCT', 'SELL', 'pass']
OBJS = ['', 'WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL',
        'FERTILIZER', 'COW', 'SHEEP', 'GOOSE', 'PLANT', 'WEED', 'PASTURE', 'COOP']
KI = {k: i for i, k in enumerate(KINDS)}
OI = {o: i for i, o in enumerate(OBJS)}
NK, NO = len(KINDS), len(OBJS)
NUMC = 19                       # _cf 里的数值列(去掉 kind/crop/obj 三个字符串)
NC = NK + NO + NUMC             # 每个候选的特征宽度 = 55
NEG = 63                        # train: 每行干扰项个数
CAPV = 3000                     # valid: 候选硬上限(窄菜单 max 1538, 宽菜单 max 2310; 太低会整行丢 -> 污染命中率)
STRIDE = 4                      # valid: 抽行步长


def cand_vec(c):
    """_cf 的 22 元组 -> NC 维。字符串列走 one-hot, 其余原样。"""
    v = np.zeros(NC, dtype=np.float32)
    v[KI.get(c[0], NK - 1)] = 1.0
    o = c[7] if c[7] else c[1]
    v[NK + OI.get(o, 0)] = 1.0
    j = NK + NO
    v[j:j + NUMC] = [c[2], c[3], c[4], c[5], c[6], c[8], c[9], c[10], c[11], c[12],
                     c[13], c[14], c[15], c[16], c[17], c[18], c[19], c[20], c[21]]
    return v


def jsonl_to_npz(src, dst, gidx, mode):
    G, C, M, Y, NFULL = [], [], [], [], []
    ng = None
    rid = -1
    with open(src) as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            cs, y = d['c'], d['y']
            if len(cs) < 2 or y < 0 or y >= len(cs):
                continue
            rid += 1
            nfull = len(cs)
            if mode == 'valid':
                if rid % STRIDE:
                    continue
                if nfull > CAPV:                       # 极长行整行丢弃, 不伪造菜单
                    continue
                sel = list(range(nfull))
            else:
                if nfull > NEG + 1:
                    # 播种只用 (局号, 行号) => 两臂抽到同一批干扰项
                    rng = np.random.default_rng(gidx * 1000003 + rid)
                    pool = np.concatenate([np.arange(y), np.arange(y + 1, nfull)])
                    sel = list(rng.choice(pool, NEG, replace=False))
                    sel.append(y)
                    rng.shuffle(sel)
                else:
                    sel = list(range(nfull))
            y2 = sel.index(y)
            if ng is None:
                ng = len(d['g'])
            elif len(d['g']) != ng:
                continue
            G.append(np.asarray(d['g'], dtype=np.float32))
            for i in sel:
                C.append(cand_vec(cs[i]))
            M.append(len(sel))
            Y.append(y2)
            NFULL.append(min(nfull, 32767))
    if not G:
        return 0
    Cf = np.stack(C)
    # float16 上界 65504: G 里有钱(顶级局 >$88k)会溢出 -> G 一律 float32; C 数值都小, 先断言再降精度
    assert np.abs(Cf).max() < 60000.0, ('cand 数值溢出 float16', float(np.abs(Cf).max()))
    off = np.zeros(len(M) + 1, dtype=np.int64)
    np.cumsum(np.asarray(M, dtype=np.int64), out=off[1:])
    np.savez_compressed(dst, G=np.stack(G).astype(np.float32), C=Cf.astype(np.float16),
                        off=off, Y=np.asarray(Y, dtype=np.int16),
                        nfull=np.asarray(NFULL, dtype=np.int16))
    return len(G)


def work(args):
    arm, idx, tape, seat, mode = args
    sys.path.insert(0, SIM)
    sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    sub = arm + ('' if mode == 'train' else 'v')
    jl = '%s/%s/raw_%04d.jsonl' % (OUT, sub, idx)
    npz = '%s/%s/g_%04d.npz' % (OUT, sub, idx)
    if os.path.exists(npz):
        return (idx, 0, 0)
    for p in (jl, jl + '.err'):
        if os.path.exists(p):
            os.remove(p)
    os.environ['BC_DUMP'] = jl
    os.environ['BC_RATE'] = '1.0'
    os.environ['BC_ERR'] = jl + '.err'
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(ARMS[arm], 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tape))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(a.agent(o0), b.agent(o1))
        else:
            g.step(b.agent(o0), a.agent(o1))
    n = jsonl_to_npz(jl, npz, idx, mode) if os.path.exists(jl) else 0
    err = os.path.getsize(jl + '.err') if os.path.exists(jl + '.err') else 0
    if os.path.exists(jl):
        os.remove(jl)
    return (idx, n, err)


if __name__ == '__main__':
    from multiprocessing import Pool
    arm = sys.argv[1]
    ngame = int(sys.argv[2])
    procs = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    mode = sys.argv[4] if len(sys.argv) > 4 else 'train'
    sub = arm + ('' if mode == 'train' else 'v')
    os.makedirs(OUT + '/' + sub, exist_ok=True)
    tapes = sorted(glob.glob(OURBAND + '/*.json'))
    # valid 用后段局号, 与 train 不重叠(按局切, 不按行切, 避免同局泄漏)
    base = 0 if mode == 'train' else 500
    jobs = [(arm, base + i, tapes[(base + i) % len(tapes)], (base + i) % 2, mode) for i in range(ngame)]
    t0 = time.time()
    tot = 0
    errs = 0
    with Pool(procs) as P:
        for r in P.imap_unordered(work, jobs):
            tot += r[1]
            errs += (1 if r[2] else 0)
            if r[0] % 20 == 0:
                print('  g%04d n=%d  累计 %d 行  %.0fs' % (r[0], r[1], tot, time.time() - t0), flush=True)
    print('arm %s [%s]: %d 局 -> %d 行, dump 异常局 %d, %.0fs' % (arm, mode, ngame, tot, errs, time.time() - t0))
    print('  NC=%d NEG=%d CAPV=%d STRIDE=%d -> %s/%s/' % (NC, NEG, CAPV, STRIDE, OUT, sub))
