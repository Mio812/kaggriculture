# -*- coding: utf-8 -*-
# 自搜路线 —— 第 1 步:地形勘测 + 爬山。
#
# 地基已验(route_lab.py):录制无损 48/48 逐字节;内循环 0.0149 s/局 ⇒ 12 核 290 万局/小时。
#
# 搜什么:从 vN22c 录下来的 719 步路线出发, 做局部变异并全局重放评估。
#   这跟以前的 CEM 有本质区别 —— CEM 搜的是 16 个参数(表达力被执行器架构锁死),
#   这里搜的是【动作序列本身】, 能表达任何执行器写不出来的行为。
#   (RUNS L887: 剩余缺口用当前执行器架构的任何参数都够不到)
#
# 信号选择:爬山用【平均钱差】当梯度(密), 过闸看【胜率】(官方只认胜负, score-is-winrate-not-money)。
#   理由: 48 局的胜率只有 48 个台阶, 当梯度太粗; 钱差与胜负同向但连续。
#   ⛔ 因此任何"改进"最后必须用胜率复核, 不许只报钱。
import os, sys, json, glob, time, random, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
POOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite'
OUT = '/mnt/d/kaggle/data/index/routes'

_T = None       # worker 内缓存: [(tape_actions, seed, my_seat)]


def _load(paths):
    global _T
    if _T is None:
        _T = []
        for p in paths:
            m = json.load(open(p))
            _T.append((m['tape'], int(m['seed']), 1 - m['seat']))
    return _T


def _play(args):
    """一条路线打一批录带。返回逐局钱差。"""
    route, paths, idxs = args
    sys.path.insert(0, SIM)
    import kagsim
    T = _load(paths)
    out = []
    for k in idxs:
        tape, seed, seat = T[k]
        g = kagsim.Game(seed)
        for i in range(719):
            A = route[i]; B = tape[i]
            g.step(A, B) if seat == 0 else g.step(B, A)
        f = g.observe(0)['farms']
        out.append(float(f[seat]['money'] - f[1 - seat]['money']))
    return out


def vocab(paths):
    """从【稳定精英池】里提取动作词表 —— 变异只在真人真的用过的动作里挑, 不瞎造。"""
    fv = collections.Counter(); hv = collections.Counter()
    for p in paths:
        for a in json.load(open(p))['tape']:
            fv[tuple(a['farmer'])] += 1
            for h in a['hands']:
                hv[tuple(h)] += 1
    return fv, hv


def mutate(route, fv, hv, rng, k=1):
    """k 处单步变异。只动 farmer 与 hands(市场单与商店库存耦合, 单独变异多半非法)。"""
    r = [dict(a) for a in route]
    for _ in range(k):
        t = rng.randrange(719)
        a = dict(r[t]); a['hands'] = [list(x) for x in a['hands']]
        if a['hands'] and rng.random() < 0.5:
            j = rng.randrange(len(a['hands']))
            a['hands'][j] = list(rng.choice(hv))
        else:
            a['farmer'] = list(rng.choice(fv))
        r[t] = a
    return r


if __name__ == '__main__':
    from multiprocessing import Pool
    MODE = sys.argv[1] if len(sys.argv) > 1 else 'survey'
    N_SCREEN = int(os.environ.get('NSCREEN', '12'))
    paths = sorted(glob.glob(POOL + '/*.json'))
    fvc, hvc = vocab(paths)
    fv = [list(x) for x, _ in fvc.most_common(20)]
    hv = [list(x) for x, _ in hvc.most_common(40)]
    base = json.load(open(OUT + '/seed_route_vN22c.json'))
    rng = random.Random(20260911)

    print('池 %d 条录带;动作词表: farmer %d 种 / hands %d 种' % (len(paths), len(fv), len(hv)))
    print('  farmer 前 8: %s' % ' '.join('%s(%d)' % ('/'.join(x), c) for x, c in fvc.most_common(8)))
    print('  hands  前 6: %s' % ' '.join('%s(%d)' % ('/'.join(map(str, x)), c) for x, c in hvc.most_common(6)))
    print()

    ALL = list(range(len(paths)))
    SCREEN = ALL[:N_SCREEN]
    P = Pool(12, maxtasksperchild=40)

    def ev(routes, idxs):
        return [np.array(x, float) for x in
                P.map(_play, [(r, paths, idxs) for r in routes])]

    t0 = time.time()
    b_all = ev([base], ALL)[0]
    b_scr = b_all[SCREEN]
    print('基线(vN22c 冻结路线):全池 胜 %d/%d = %.1f%%  均钱差 %+.0f;筛选集 %d 局 均 %+.0f  [%.1fs]'
          % (int((b_all > 0).sum()), len(b_all), 100.0 * (b_all > 0).mean(), b_all.mean(),
             len(SCREEN), b_scr.mean(), time.time() - t0), flush=True)
    print()

    if MODE == 'survey':
        # 地形勘测: 随机单步变异里有多少真的改变了结果? 多少是改善?
        NS = int(os.environ.get('NSURVEY', '600'))
        for k in (1, 4, 16):
            cands = [mutate(base, fv, hv, rng, k) for _ in range(NS)]
            t1 = time.time()
            res = ev(cands, SCREEN)
            d = np.array([r.mean() for r in res]) - b_scr.mean()
            nz = int((np.abs(d) > 1).sum())
            up = int((d > 0).sum())
            print('k=%-3d 变异 %d 个: 改变结果 %4d (%4.1f%%) · 改善 %4d (%4.1f%%) · '
                  '最好 %+8.0f · 中位 %+7.0f   [%.0fs, %.4f s/候选]'
                  % (k, NS, nz, 100.0 * nz / NS, up, 100.0 * up / NS, d.max(), np.median(d),
                     time.time() - t1, (time.time() - t1) / NS), flush=True)
        print()
        print('读法:改变率太低 => 单步变异大多被引擎吞掉, 需要更粗的算子(段级/日级);')
        print('      改善率接近 50%% => 地形平坦(噪声主导);明显 <50%% 但有正尾 => 可以爬。')
    P.close(); P.join()
