# -*- coding: utf-8 -*-
# M4:CEM 搜 vR2 的 28 维基因组 —— 适应度 = 对【活体】对手的钱差(不是冻结录带!)
#
# 为什么现在才能搜(0911):
#   · vR2 单侧 0.03 s/局(G1 过), 路线型对手 r5 0.13 s / tt_pub 0.05 s => 一个候选 24 局 ≈ 5 s
#   · 执行器已稳:0 异常 · 0 丢任务 · 杂草压住;手调六轮止步 $60-75k, 再手调 = 邻域走一步(不做)
# ⛔ 适应度里没有任何冻结录带 —— 今天两次"池内涨、活体不涨"都是它骗的。
# ⛔ 搜索用钱差当梯度(密), 最终判据看胜率(官方只认胜负);精英另过 G2(6 活体 × 10 种子 × 双席)。
import os, sys, json, time, math, random, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from planc import Genome, CROP_NAMES
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
VR2 = '/mnt/d/kaggle/kaggriculture/dev_vR2.py'
OUT = '/mnt/d/kaggle/data/index/cem_vr2'

# (字段, 类型, 下界, 上界)   类型: i 整数 / f 浮点 / c 作物类别
SPEC = [
    ('q_ne_day', 'i', 0, 20), ('q_sw_day', 'i', 4, 40), ('animal_ring', 'i', 0, 2),
    ('crop_inner', 'c', 0, 4), ('crop_mid', 'c', 0, 4), ('crop_outer', 'c', 0, 4),
    ('zone_tiles', 'i', 10, 30),
    ('p1_end', 'i', 1, 8), ('p2_end', 'i', 8, 18), ('p3_end', 'i', 18, 27),
    ('hands_p1', 'i', 1, 12), ('hands_p2', 'i', 2, 15), ('hands_p3', 'i', 2, 15), ('hands_p4', 'i', 1, 12),
    ('cows', 'i', 0, 12), ('sheep', 'i', 0, 12), ('geese', 'i', 0, 8),
    ('wheat_tiles', 'i', 0, 45), ('melon_tiles', 'i', 0, 25), ('straw_tiles', 'i', 0, 40),
    ('seed_stop_day', 'i', 20, 29),
    ('floor_k_milk', 'f', 0.1, 1.0), ('floor_k_wool', 'f', 0.1, 1.0), ('floor_k_straw', 'f', 0.1, 1.0),
    ('floor_k_melon', 'f', 0.1, 1.0), ('floor_k_wheat', 'f', 0.1, 1.0), ('floor_k_egg', 'f', 0.1, 1.0),
    ('drip_units', 'i', 1, 20), ('cash_reserve', 'i', 0, 2000), ('pivot_mode', 'i', 0, 15),
]
D = len(SPEC)
CROPS_C = ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO')

# 活体适应度面板:(文件, 种子数) —— 五个血统均匀, r5 只是陪练之一(USER 0911:「为什么你还在纠结于 r5」;
# r5 是注定淘汰的公开血统, 向它对齐 = 向下坠的靶子对齐)。对照系是引擎上界(LP $123-163k), 不是任何对手。
PANEL = [('vF1_r5.py', 2), ('tt_pub.py', 2), ('vN22c.py', 2), ('vN22a.py', 2), ('vN14a.py', 2)]


def decode(z):
    """归一化向量 [0,1]^D -> Genome"""
    kw = {}
    for (k, t, lo, hi), v in zip(SPEC, z):
        v = min(1.0, max(0.0, float(v)))
        if t == 'i':
            kw[k] = int(round(lo + v * (hi - lo)))
        elif t == 'f':
            kw[k] = lo + v * (hi - lo)
        else:
            kw[k] = CROPS_C[min(4, int(v * 5))]
    g = Genome(**kw)
    # 一致性修正
    g.p2_end = max(g.p2_end, g.p1_end + 2); g.p3_end = max(g.p3_end, g.p2_end + 2)
    return g


def encode(g):
    z = []
    for k, t, lo, hi in SPEC:
        v = getattr(g, k)
        if t == 'c':
            z.append((CROPS_C.index(v) + 0.5) / 5.0)
        else:
            z.append((float(v) - lo) / float(hi - lo))
    return np.array(z, float)


_MOD = None
_OPP = {}


def _mod():
    global _MOD
    if _MOD is None:
        sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
        import grand_arena as GA
        _MOD = GA.load_agent(VR2, 'vr2')
    return _MOD


def _opp(name):
    if name not in _OPP:
        sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
        import grand_arena as GA
        _OPP[name] = GA.load_agent(DEV + '/' + name, 'o_' + name.replace('.py', ''))
    return _OPP[name]


def _fit(args):
    """一个候选打完整个面板, 返回 (均钱差, 胜场, 总局)"""
    z, seed0 = args
    sys.path.insert(0, SIM)
    import kagsim
    m = _mod()
    m.GENOME = decode(z)
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    diffs = []; wins = 0
    for opp, ns in PANEL:
        b = _opp(opp)
        for si in range(ns):
            seed = seed0 + 7919 * si
            for seat in (0, 1):
                g = kagsim.Game(int(seed))
                for i in range(719):
                    o0, o1 = g.observe(0), g.observe(1)
                    try: A = m.agent(o0 if seat == 0 else o1)
                    except Exception: A = dict(PASS)
                    try: B = b.agent(o1 if seat == 0 else o0)
                    except Exception: B = dict(PASS)
                    g.step(A, B) if seat == 0 else g.step(B, A)
                f = g.observe(0)['farms']
                d = float(f[seat]['money'] - f[1 - seat]['money'])
                diffs.append(d); wins += (d > 0)
    return float(np.mean(diffs)), wins, len(diffs)


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    GENS = int(os.environ.get('GENS', '30'))
    POP = int(os.environ.get('POP', '48'))
    ELITE = int(os.environ.get('ELITE', '12'))
    TAG = os.environ.get('TAG', 'A')
    rng = np.random.default_rng(int(os.environ.get('SEED', '20260911')))
    start = Genome()                             # 默认从手调默认值出发
    if os.environ.get('CEM_START'):              # 或从指定基因组 JSON 出发(测"掉进小畜群盆地"假设)
        j = json.load(open(os.environ['CEM_START']))
        j = j.get('genome', j)
        start = Genome(**{k: v for k, v in j.items() if k in Genome.__dataclass_fields__})
        print('起点基因组: %s' % os.environ['CEM_START'])
    mu = encode(start)
    sigma = np.full(D, 0.18)
    P = Pool(12, maxtasksperchild=6)
    print('CEM × vR2:%d 维,种群 %d,精英 %d,%d 代;面板 %s'
          % (D, POP, ELITE, GENS, ' '.join('%s×%d' % (o.replace('.py', ''), n) for o, n in PANEL)))
    print('适应度 = 均钱差(每候选 %d 局);活体对手, 无录带' % (2 * sum(n for _, n in PANEL)))
    print()
    t0 = time.time()
    base = _fit((mu, 1000003))
    print('起点(手调默认): 均钱差 %+.0f  胜 %d/%d   [%.1fs/候选]' % (base[0], base[1], base[2], time.time() - t0), flush=True)
    print()
    hdr = '%4s %11s %8s %11s %8s %7s %8s' % ('代', '最优钱差', '最优胜', '精英均', 'σ均', '用时', '接受')
    print(hdr); print('-' * len(hdr))
    best_ever = (base[0], mu.copy(), base)
    for gen in range(1, GENS + 1):
        Z = np.clip(rng.normal(mu, sigma, size=(POP, D)), 0, 1)
        Z[0] = mu                                       # 精英保留
        seed0 = 1000003 + 100000 * (gen % 7)            # 每代换种子块, 防过拟合到一批局
        res = P.map(_fit, [(z, seed0) for z in Z])
        f = np.array([r[0] for r in res])
        idx = np.argsort(-f)[:ELITE]
        el = Z[idx]
        mu = 0.7 * mu + 0.3 * el.mean(axis=0)
        sigma = np.maximum(0.03, 0.7 * sigma + 0.3 * el.std(axis=0))
        j = int(idx[0])
        acc = ''
        if f[j] > best_ever[0]:
            best_ever = (f[j], Z[j].copy(), res[j]); acc = '★'
            json.dump({'z': list(map(float, Z[j])), 'genome': decode(Z[j]).__dict__,
                       'fit': res[j]}, open(OUT + '/best_%s.json' % TAG, 'w'), ensure_ascii=False)
        print('%4d %11.0f %5d/%-2d %11.0f %8.3f %6.0fs %8s'
              % (gen, f[j], res[j][1], res[j][2], f[idx].mean(), sigma.mean(), time.time() - t0, acc), flush=True)
    P.close(); P.join()
    print()
    print('=' * 70)
    g = decode(best_ever[1])
    print('最优基因组(均钱差 %+.0f, 胜 %d/%d):' % (best_ever[0], best_ever[2][1], best_ever[2][2]))
    for k, t, lo, hi in SPEC:
        v = getattr(g, k)
        print('   %-14s %s' % (k, ('%.2f' % v) if isinstance(v, float) else v))
    print('=' * 70)
    print('落地: %s/best_%s.json  ⇒ 下一步用 vr2_smoke.py / G2 活体复核' % (OUT, TAG))
