# -*- coding: utf-8 -*-
# 两个提交包直接对打(0915):同一市场里双方都会反应, 每个种子两席各一局(镜像配对), 引擎随机店序。报胜场 / 均差 / 分席。
#   用法: NSEED=16 NPROC=8 python intent/h2h_pkg.py <A.py> <B.py>
import os, sys, json, time, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
A_PATH, B_PATH = sys.argv[1], sys.argv[2]; NSEED = int(os.environ.get('NSEED', '16')); NPROC = int(os.environ.get('NPROC', '8')); SEED0 = int(os.environ.get('SEED0', '2400001'))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def game(args):
    seed, a_seat = args
    import kagsim
    A = load(A_PATH, 'pkgA'); B = load(B_PATH, 'pkgB'); mods = {a_seat: A, 1 - a_seat: B}
    for m in mods.values():
        try: m._state.clear()
        except Exception: pass
    g = kagsim.Game(seed); mx = 0.0
    for t in range(719):
        acts = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t; t1 = time.time(); acts[s] = mods[s].agent(o, None); mx = max(mx, time.time() - t1)
        g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; ma, mb = f[a_seat]['money'], f[1 - a_seat]['money']
    return {'seed': seed, 'a_seat': a_seat, 'a': ma, 'b': mb, 'shops': [s[:5] for s in (g.observe(0)['town'] or {}).get('unlocked_shops', [])], 'maxstep': round(mx, 2)}


if __name__ == '__main__':
    jobs = [(SEED0 + i, s) for i in range(NSEED) for s in (0, 1)]; t0 = time.time()
    with mp.Pool(NPROC) as pool: res = pool.map(game, jobs)
    wa = sum(1 for r in res if r['a'] > r['b']); n = len(res); mg = sum(r['a'] - r['b'] for r in res) / n
    s0 = [r for r in res if r['a_seat'] == 0]; s1 = [r for r in res if r['a_seat'] == 1]
    print('%s vs %s: A 胜 %d/%d (%.0f%%) 均差 %+.0f | A 坐席0 %d/%d 席1 %d/%d | 单步最大 %.2fs | %.0fs' % (os.path.basename(A_PATH), os.path.basename(B_PATH), wa, n, 100 * wa / n, mg, sum(1 for r in s0 if r['a'] > r['b']), len(s0), sum(1 for r in s1 if r['a'] > r['b']), len(s1), max(r['maxstep'] for r in res), time.time() - t0))
    for r in sorted(res, key=lambda r: r['a'] - r['b'])[:4] + sorted(res, key=lambda r: r['a'] - r['b'])[-3:]: print('  seed %d 席%d A %.0f B %.0f 差 %+.0f 店序 %s' % (r['seed'], r['a_seat'], r['a'], r['b'], r['a'] - r['b'], r['shops']))
