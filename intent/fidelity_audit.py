# -*- coding: utf-8 -*-
# 录带尺子的保真度审计 —— 本该在任何池子评测【之前】做的一步(doctrine 一·7 双问自检)。
#
# 触发: top100 池上 vN22c / r5 / tt_pub 三个不同强度的臂全部 178/178 = 100%。
#       三臂同分 = 坏仪器的典型形态, 不是结果。
# 单局开箱已排除两种解释: 录带内容真实(719 步全是真动作)、seed 正确(席位 0 复现到 0.4%)。
# 剩下两个嫌疑:
#   ① 跨席位放带: 两块农田的 LOCKED 区是镜像的, 把 seat0 的带放到 seat1 => 位移全错 => 对手被废掉
#      (旧池 mass_eval/xval 都是 `for s in (0,1)` + 带放 1-s, 一半的局对手是残废)
#   ② 引擎保真度: kagsim 与官方引擎的分歧会随 719 步累积
# 本脚本只量②: 双席都放【原生席位】重放, 与官方 rewards 逐局比。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
PARQ = '/mnt/d/kaggle/data/parquet/replays_2026-09.parquet'
IDX = '/mnt/d/kaggle/data/index'


def _w(args):
    ep, rg = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import pyarrow.parquet as pq, kagsim
    try:
        t = pq.ParquetFile(PARQ).read_row_group(rg, columns=['episode_id', 'replay_json'])
        ids = t.column(0).to_pylist()
        d = json.loads(t.column(1)[ids.index(ep)].as_py())
        st = d['steps']
        if len(st) < 719:
            return None

        def tape(seat):
            out = []
            for i in range(719):
                a = st[i][seat].get('action')
                if not isinstance(a, dict):
                    return None
                out.append({'farmer': a.get('farmer') or ['PASS'],
                            'hands': list(a.get('hands') or []),
                            'market': list(a.get('market') or [])})
            return out
        T0, T1 = tape(0), tape(1)
        if T0 is None or T1 is None:
            return None
        g = kagsim.Game(int(d['info']['seed']))
        for i in range(719):
            g.step(T0[i], T1[i])
        f = g.observe(0)['farms']
        r = d['rewards']
        return (ep, float(r[0]), float(r[1]), float(f[0]['money']), float(f[1]['money']))
    except Exception:
        return None


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    M = {int(k): v for k, v in json.load(open(IDX + '/parquet_09_rg.json')).items()}
    eps = [m['ep'] for m in
           [json.load(open(f)) for f in sorted(glob.glob(
               '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top100/*.json'))]]
    eps = sorted(set(int(e) for e in eps))[:N]
    print('保真度审计: %d 局 · 双席均放原生席位 · 与官方 rewards 对比' % len(eps), flush=True)
    P = Pool(12, maxtasksperchild=1)
    res = [x for x in P.map(_w, [(e, M[e]) for e in eps if e in M]) if x]
    P.close(); P.join()

    er = []
    win_ok = 0
    for ep, r0, r1, m0, m1 in res:
        er += [abs(m0 - r0) / max(1.0, abs(r0)), abs(m1 - r1) / max(1.0, abs(r1))]
        if (r0 > r1) == (m0 > m1):
            win_ok += 1
    er = np.array(er) * 100.0
    print()
    print('=' * 78)
    print('逐席位相对误差(%%):  中位 %.1f   p75 %.1f   p90 %.1f   最大 %.1f   <5%% 的占 %.0f%%'
          % (np.median(er), np.percentile(er, 75), np.percentile(er, 90), er.max(),
             100.0 * (er < 5).mean()))
    print('胜负方向一致: %d/%d = %.0f%%   <== 尺子只认胜负, 这一行才是承重的'
          % (win_ok, len(res), 100.0 * win_ok / len(res)))
    print('=' * 78)
    for ep, r0, r1, m0, m1 in sorted(res, key=lambda x: -abs(x[3] - x[1]))[:8]:
        print('  %d  官方 %8.0f/%8.0f   本机 %8.0f/%8.0f   %s'
              % (ep, r0, r1, m0, m1, '方向一致' if (r0 > r1) == (m0 > m1) else '★方向翻转'))
    json.dump([list(x) for x in res], open(IDX + '/fidelity_audit.json', 'w'))
