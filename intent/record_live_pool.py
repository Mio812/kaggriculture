# -*- coding: utf-8 -*-
# 录一个「活体对手」的带池(0915):对手 agent(公开 main.py)与我方包在 64 个前两店前缀 × K 个随机未来店序里各打一局(店序固定, 种子固定),
#   记录对手每步返回的动作 → 与 ladder_opp_tapes_* 同格式的带文件(ep/seed/seat/shops/tape/bank/opp_bank/won), 供尺子(FIX_SHOPS)与前缀表使用。
#   用法: OPP=/home/mio/kaggriculture/dev/ext_ahmed43.py OUT=/mnt/d/kaggle/data/analysis/v43_pool K=4 NPROC=8 python intent/record_live_pool.py <our_pkg.py>
import os, sys, json, time, random, importlib.util, itertools, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR = sys.argv[1]; OPP = os.environ['OPP']; OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/analysis/v43_pool'); K = int(os.environ.get('K', '4')); NPROC = int(os.environ.get('NPROC', '8'))
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
NAME = os.environ.get('NAME', os.path.basename(OPP)[:-3])
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def game(args):
    import kagsim
    idx, pre, k, seed, shops, opp_seat = args
    A = load(OUR, 'ours'); B = load(OPP, 'opp'); mods = {1 - opp_seat: A, opp_seat: B}
    for m in mods.values():
        try: m._state.clear()
        except Exception: pass
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); tape = []
    for t in range(719):
        acts = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t
            try: acts[s] = mods[s].agent(o, None)
            except Exception: acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
        tape.append(acts[opp_seat]); g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    rec = {'ep': 'live_%s_%03d' % (NAME, idx), 'seed': seed, 'name': NAME, 'seat': opp_seat, 'bank': f[opp_seat]['money'], 'opp_bank': f[1 - opp_seat]['money'], 'won': int(f[opp_seat]['money'] > f[1 - opp_seat]['money']), 'day': '29', 'shops': shops, 'money': 0, 'tape': tape, 'source': 'live_vs_' + os.path.basename(OUR)}
    reps = []                                                          # 0924(USER): 闸门必须能报 book 命中率与三层归因 ⇒ 记下我方每次再选走的是哪一层
    try:
        for x in ((getattr(A, '_J1', None) or {}).get('repicks') or []):
            reps.append({k: x.get(k) for k in ('step', 'from', 'to', 'book', 'prior', 'evaluated', 'model', 'cands')})
    except Exception: pass
    rec['our_repicks'] = reps
    try: rec['our_mlock'] = list((getattr(A, '_J1', None) or {}).get('mlock') or [])   # 0925 镜像锁日志
    except Exception: pass
    for _k, _nm in (('our_sh', '_SH'), ('our_sh2', '_SH2')):                    # 0927 影子状态(在线 / 失效步与原因)
        try: rec[_k] = {k: v for k, v in (getattr(A, _nm, None) or {}).items() if k in ('on', 'off_at', 'n')}
        except Exception: pass
    try: rec['our_look'] = list((getattr(A, '_ALK', None) or {}).get('log') or [])  # 0927 h47 自适应前瞻切换记录
    except Exception: pass
    fn = os.path.join(OUT, '%s_s%d.json' % (rec['ep'], opp_seat)); json.dump(rec, open(fn + '.tmp', 'w')); os.replace(fn + '.tmp', fn)   # 原子写
    return (pre, k, opp_seat, rec['won'], f[opp_seat]['money'] - f[1 - opp_seat]['money'])
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); rng = random.Random(int(os.environ.get('GRID_SEED', '915'))); jobs = []; idx = 0   # 0924: 网格可换(闸门须与 book 建表网格不相交)
    PL = os.environ.get('PREFIX_BOOK')                                 # 0924: 只在 book 覆盖的 (我方席位|前三店) 上出局面, 4-8 号店与种子全新(RUNS 4510 的「种子外 + 未来店序外」标准)
    if PL:
        ents = sorted({tuple(k.split('|')[:4]) for k in json.load(open(PL))['entries']})
        for e in ents:
            my = int(e[0]); pre3 = list(e[1:4])
            for k in range(K):
                shops = pre3 + [rng.choice(SHOPS) for _ in range(5)]; seed = int(os.environ.get('SEED0', '3000001')) + idx
                jobs.append((idx, pre3[0][:5] + '|' + pre3[1][:5] + '|' + pre3[2][:5], k, seed, shops, 1 - my)); idx += 1
    for a, b in ([] if PL else itertools.product(SHOPS, SHOPS)):
        for k in range(K):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '3000001')) + idx
            jobs.append((idx, a[:5] + '|' + b[:5], k, seed, shops, idx % 2)); idx += 1
    t0 = time.time(); done = []
    if os.environ.get('FILTER_PF'):                                    # 0928: 只留前 7 家店里 披萨 + 农贸 ≥ FILTER_PF 的局(番茄块触发面定向测)
        _k = int(os.environ['FILTER_PF']); jobs = [j for j in jobs if sum(1 for x in j[4][:7] if x in ('PIZZA_SHOP', 'FARMERS_MARKET')) >= _k]
    LIMIT = int(os.environ.get('LIMIT', '0'))
    if LIMIT: jobs = jobs[:LIMIT]                                        # 0926 更正: LIMIT = 只打网格前 N 局(原先在去掉已完成局之后截断 = 每次再新跑 N 局)
    if os.environ.get('RESUME', '1') == '1':   # 0918: 续跑 —— 已有结果文件的局跳过(后台命令 10 min 上限, 大池分多次调用)
        keep = []
        for j in jobs:
            f = os.path.join(OUT, 'live_%s_%03d_s%d.json' % (NAME, j[0], j[5]))
            if os.path.exists(f):
                try:
                    r = json.load(open(f))
                    if r.get('shops') == j[4]: done.append((j[1], j[2], j[5], r['won'], r['bank'] - r['opp_bank'])); continue   # 0920: 店序不一致(K 不同的旧文件)⇒ 重录覆盖
                except Exception: pass
            keep.append(j)
        jobs = keep; print('续跑: 已有 %d 局, 待跑 %d 局' % (len(done), len(jobs)), flush=True)
    with mp.Pool(NPROC, maxtasksperchild=int(os.environ.get('MAXTASKS', '8'))) as pool: res = pool.map(game, jobs, chunksize=2) if jobs else []
    res = done + res
    w = sum(r[3] for r in res); print('%s vs %s: 对手胜 %d/%d (%.0f%%) 均差(对手视角) %+.0f | %d 局写入 %s [%.0fs]' % (NAME, os.path.basename(OUR), w, len(res), 100 * w / len(res), sum(r[4] for r in res) / len(res), len(res), OUT, time.time() - t0))
    import collections; byp = collections.defaultdict(list)
    for pre, k, s, won, mg in res: byp[pre].append(won)
    worst = sorted(byp.items(), key=lambda kv: -sum(kv[1]))[:12]; print('对手赢得最多的前缀:', [(p, sum(v), len(v)) for p, v in worst])
