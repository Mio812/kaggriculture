# -*- coding: utf-8 -*-
# 定位本机引擎与官方引擎的【首次分歧点】。
#
# 上游读数(fidelity_audit, 60 局): 双席原生录带重放, 逐席误差中位 21.6%, 胜负方向只对 53%。
# 确定性系统 + 同 seed + 同双方动作 => 结果必须逐字节复现。做不到 = 本机引擎与官方有分歧。
# 分歧要么可修(某个机制实现错了, 早期就分叉), 要么结构性(RNG 流不同, 如 weedSpawnChance=0.005)。
# 回放里每步都带 observation, 直接逐步对: 第一个不一致的字段就是靶子。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
PARQ = '/mnt/d/kaggle/data/parquet/replays_2026-09.parquet'
IDX = '/mnt/d/kaggle/data/index'


def tiles_sig(f):
    out = []
    for y, row in enumerate(f['tiles']):
        for x, t in enumerate(row):
            if t is None:
                out.append('.')
            elif isinstance(t, str):
                out.append('L')
            elif isinstance(t, dict):
                out.append(str(t.get('kind'))[:1] + str(t.get('crop') or t.get('animal') or '')[:2])
            else:
                out.append('?')
    return ''.join(out)


def _w(args):
    ep, rg = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import pyarrow.parquet as pq, kagsim
    t = pq.ParquetFile(PARQ).read_row_group(rg, columns=['episode_id', 'replay_json'])
    ids = t.column(0).to_pylist()
    d = json.loads(t.column(1)[ids.index(ep)].as_py())
    st = d['steps']
    if len(st) < 719:
        return None

    def tape(seat):
        return [{'farmer': (st[i][seat].get('action') or {}).get('farmer') or ['PASS'],
                 'hands': list((st[i][seat].get('action') or {}).get('hands') or []),
                 'market': list((st[i][seat].get('action') or {}).get('market') or [])}
                for i in range(719)]
    T = [tape(0), tape(1)]
    g = kagsim.Game(int(d['info']['seed']))
    for i in range(719):
        o = g.observe(0)
        ref = st[i][0].get('observation') or {}
        rf = ref.get('farms')
        if rf:
            for w in (0, 1):
                if abs(float(o['farms'][w]['money']) - float(rf[w]['money'])) > 0.5:
                    return (ep, i, 'money[%d]' % w, float(o['farms'][w]['money']), float(rf[w]['money']))
                a = tiles_sig(o['farms'][w]); b = tiles_sig(rf[w])
                if a != b:
                    k = next(j for j in range(min(len(a), len(b))) if a[j] != b[j])
                    return (ep, i, 'tiles[%d]@%d' % (w, k), a[k:k + 3], b[k:k + 3])
        g.step(T[0][i], T[1][i])
    return (ep, -1, 'IDENTICAL', 0, 0)


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    M = {int(k): v for k, v in json.load(open(IDX + '/parquet_09_rg.json')).items()}
    eps = sorted(set(int(json.load(open(f))['ep']) for f in
                     sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top100/*.json'))))
    eps = [e for e in eps if e in M][:N]
    print('首次分歧定位: %d 局, 逐步对 money 与 tiles' % len(eps), flush=True)
    P = Pool(12, maxtasksperchild=1)
    res = [x for x in P.map(_w, [(e, M[e]) for e in eps]) if x]
    P.close(); P.join()
    print()
    print('%-12s %6s  %-16s %-14s %-14s' % ('episode', '步', '字段', '本机', '官方'))
    print('-' * 70)
    for ep, i, fld, a, b in sorted(res, key=lambda x: x[1]):
        print('%-12d %6s  %-16s %-14s %-14s' % (ep, i if i >= 0 else '—', fld, str(a)[:14], str(b)[:14]))
    ok = sum(1 for x in res if x[1] < 0)
    steps = [x[1] for x in res if x[1] >= 0]
    print()
    print('逐字节复现 %d/%d;分歧步中位 %s(共 719 步 = 30 天 × 24 小时)'
          % (ok, len(res), sorted(steps)[len(steps) // 2] if steps else '—'))
    c = collections.Counter(x[2].split('[')[0].split('@')[0] for x in res if x[1] >= 0)
    print('首个分歧字段: %s' % dict(c))
