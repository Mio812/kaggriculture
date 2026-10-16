# -*- coding: utf-8 -*-
# 状态索引补全:回放已被滚动窗口剪掉的录带, 用 kagsim(= 官方引擎, 逐字节复现)按【两席原带 + 原局种子】重放, 取 144/216/288/360 步状态哈希。
# 键与 tape_states.py 完全一致(tiles/tiles_nw/farmer/shed/seeds/money/quads)。用法: python intent/tape_states_sim.py [tapes_all dir]
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import tape_states as TS
import kagsim
AN = '/mnt/d/kaggle/data/analysis'
IDX = '/mnt/d/kaggle/data/index'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def sim_states(ep, seed, t0, t1):
    g = kagsim.Game(int(seed))
    out = {0: {}, 1: {}}
    for i in range(361):
        if i in TS.BOUNDS:
            for seat in (0, 1):
                out[seat][str(i)] = TS.farm_state(g.observe(seat), seat)
        a = t0[i] if i < len(t0) else PASS
        b = t1[i] if i < len(t1) else PASS
        g.step(a, b)
    return {'%s_s0' % ep: out[0], '%s_s1' % ep: out[1]}


if __name__ == '__main__':
    from multiprocessing import Pool
    d = sys.argv[1] if len(sys.argv) > 1 else AN + '/tapes_all'
    path = IDX + '/tape_states.json'
    S = json.load(open(path)) if os.path.exists(path) else {}
    eps = {}
    for f in glob.glob(d + '/*.json'):
        b = os.path.basename(f)[:-5]
        ep, seat = b.rsplit('_s', 1)
        eps.setdefault(ep, {})[int(seat)] = f
    todo = [(ep, fs) for ep, fs in eps.items() if ('%s_s0' % ep not in S or '%s_s1' % ep not in S) and 0 in fs and 1 in fs]
    print('录带集 %d 局, 已有状态 %d, 需仿真补全 %d' % (len(eps), len(eps) - len(todo), len(todo)), flush=True)

    def job(args):
        ep, fs = args
        j0 = json.load(open(fs[0])); j1 = json.load(open(fs[1]))
        seed = j0.get('seed') or j1.get('seed')
        if seed is None:
            return {}
        return sim_states(ep, seed, j0['tape'], j1['tape'])
    t0 = time.time()
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=100)
    n = 0
    for r in P.imap_unordered(job, todo, chunksize=8):
        S.update(r); n += 1
        if n % 200 == 0:
            print('  %d/%d [%.0fs]' % (n, len(todo), time.time() - t0), flush=True)
    P.close(); P.join()
    json.dump(S, open(path, 'w'))
    print('补全后索引 %d 席位 [%.0fs]' % (len(S), time.time() - t0))
