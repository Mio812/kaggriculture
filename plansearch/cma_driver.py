# -*- coding: utf-8 -*-
"""plansearch/cma_driver.py — 计划空间 CMA-ES 驱动(骨架;⛔本次只交 --dry-run,不跑代)

PLANSEARCH_DESIGN §3:CMA-ES, 种群 24-32, 整数取整 + 边界裁剪, 每代换一半城,
对照 = 同预算随机搜索, 留出块 2510000+ 终选前一次不碰。

搜索空间 = plansearch/knobs.json(30 维), 内部一律用归一化坐标 x ∈ [0,1]^30:
    decode(x)[k] = clip(round?(lo_k + x_k*(hi_k-lo_k)), lo_k, hi_k)
    encode(d)[k] = clip((d[k]-lo_k)/(hi_k-lo_k), 0, 1)
这样 sigma 在所有维上同尺度, 整数维的分辨率差异由 (hi-lo) 吸收。

适应度 F 由 plansearch/eval_vec.evaluate() 给(48 局/候选, 父版本 48 局走缓存)。
CMA 最小化 ⇒ tell(-F)。

`--dims a,b,c` 只搜这几个旋钮, 其余恒等于出厂 default(仍完整写进 override dict)⇒ 30+ 维一次搜不动时,
先按组开 12 维子空间(设计 §3 的种群 24-32 在 12 维上才有统计意义)。

用法:
    python cma_driver.py --dry-run --procs 12          # 出厂 _P 对账 + 编解码往返 + F(default) 必须 == 0
    python cma_driver.py --plan                        # 只打印将要跑的预算/城/对手/参数, 不跑
    python cma_driver.py --dry-run --dims straw_cap,wheat_cap,melon_cap --opps v48_agent.py,v_ik.py
    python cma_driver.py --go --gens 20 --pop 24 --procs 12 --rotate 3  # 真跑(需要 USER 明示开工)
"""
import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eval_vec as EV                                    # noqa: E402

KNOBS_PATH = os.path.join(HERE, 'knobs.json')
LOG_PATH = os.path.join(HERE, 'log.jsonl')
# 训练城池(全部 < 2510000);每代抽 --towns-per-gen 个, --rotate 时逐代平移
TOWN_POOL = tuple(1510000 + 10000 * i for i in range(10))


# ---------------------------------------------------------------- 编解码

class Space(object):
    """knobs.json 的搜索空间。dims=None ⇒ 全部旋钮;dims=[名字...] ⇒ 只搜这个子集,
    其余旋钮恒等于出厂 default(仍然写进 override dict, 让每个候选的旋钮账是完整的)。"""

    def __init__(self, path=KNOBS_PATH, dims=None):
        with open(path, encoding='utf-8') as f:
            spec = json.load(f)
        self.spec = spec
        self.all_names = list(spec['order'])
        assert set(self.all_names) == set(spec['knobs']), 'order 与 knobs 键不一致'
        self.defaults = {n: spec['knobs'][n]['default'] for n in self.all_names}
        for n in self.all_names:
            kk = spec['knobs'][n]
            assert kk['lo'] < kk['hi'], n
            assert kk['lo'] <= kk['default'] <= kk['hi'], '%s: default %s 不在 [%s,%s]' % (
                n, kk['default'], kk['lo'], kk['hi'])
        if dims:
            unknown = [d for d in dims if d not in spec['knobs']]
            assert not unknown, '⛔--dims 里有 knobs.json 没有的旋钮: %s' % unknown
            sel = set(dims)
            self.names = [n for n in self.all_names if n in sel]      # 恒按 order 排, 与 x 的下标一一对应
        else:
            self.names = list(self.all_names)
        assert self.names, '⛔--dims 选空了'
        self.k = [spec['knobs'][n] for n in self.names]
        self.n = len(self.names)
        self.fixed = {n: self.defaults[n] for n in self.all_names if n not in set(self.names)}

    def decode(self, x):
        """[0,1]^n -> 完整 _P override dict(被搜的维取整/裁剪, 没被搜的维填出厂 default)"""
        out = dict(self.fixed)
        for xi, name, kk in zip(x, self.names, self.k):
            u = min(1.0, max(0.0, float(xi)))
            v = kk['lo'] + u * (kk['hi'] - kk['lo'])
            if kk['type'] == 'int':
                v = int(round(v))
                v = min(int(kk['hi']), max(int(kk['lo']), v))
            else:
                v = float(min(kk['hi'], max(kk['lo'], v)))
            out[name] = v
        return out

    def encode(self, d):
        """override dict -> [0,1]^n(只取被搜的那些维)"""
        x = []
        for name, kk in zip(self.names, self.k):
            v = d.get(name, kk['default'])
            u = (float(v) - kk['lo']) / float(kk['hi'] - kk['lo'])
            x.append(min(1.0, max(0.0, u)))
        return x

    def x0(self):
        return self.encode(self.defaults)


# ---------------------------------------------------------------- 城轮换

def towns(gen, per_gen, rotate, pool=TOWN_POOL):
    """每代取 per_gen 座城;rotate>0 时每代平移 rotate 座(设计 §4 的「每代换一半城」)"""
    pool = list(pool)
    assert max(pool) < EV.HOLDOUT_FLOOR, '⛔城池里混进了留出块种子'
    if not rotate:
        return tuple(pool[:per_gen])
    off = (gen * rotate) % len(pool)
    return tuple(pool[(off + i) % len(pool)] for i in range(per_gen))


# ---------------------------------------------------------------- 日志

def log_line(rec, path=LOG_PATH):
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, sort_keys=True) + '\n')


def opp_args(args):
    return {'opps': [x.strip() for x in args.opps.split(',') if x.strip()], 'use_tapes': args.tapes,
            'w1': args.w1, 'w2': args.w2}


# ---------------------------------------------------------------- 注入的初始个体

def load_inject(path, space):
    """读 --inject 文件, 返回每个个体的 encode/decode 结果 + 体检。

    接受三种写法(内部归一成一种):
      ①  [ {旋钮: 值, ...}, ... ]                 —— 规格里写的纯列表
      ②  [ {"name":..., "knobs":{...}}, ... ]     —— 带名字
      ③  {"individuals": [ ②的元素 ... ]}          —— 带表头, inject_night2.json 用这种
    每个个体过一遍 encode -> decode:界外值会被裁剪、不在搜索维里的键会被丢掉、浮点会落到整数格,
    三种都点名报出来 —— 静默裁剪会让「注入的种子」和你以为注入的那个不是同一个点。
    """
    with open(path, encoding='utf-8') as f:
        raw = json.load(f)
    if isinstance(raw, dict):
        raw = raw.get('individuals', [])
    items = []
    for i, e in enumerate(raw):
        if isinstance(e, dict) and isinstance(e.get('knobs'), dict):
            items.append((e.get('name') or 'inj%d' % i, e['knobs'], e.get('note', '')))
        elif isinstance(e, dict):
            items.append(('inj%d' % i, e, ''))
        else:
            raise AssertionError('⛔--inject 第 %d 个元素不是旋钮字典: %r' % (i, e))
    assert items, '⛔--inject 文件里一个个体都没有: %s' % path

    searched, known = set(space.names), set(space.all_names)
    out = []
    for name, kn, note in items:
        unknown = sorted(set(kn) - known)
        assert not unknown, '⛔个体 %s 里有 knobs.json 没有的旋钮: %s' % (name, unknown)
        dropped = sorted(set(kn) - searched)        # 全空间里有, 但这次没搜 ⇒ encode 看不见
        clipped = []
        for k, v in kn.items():
            if k in searched:
                b = space.spec['knobs'][k]
                if float(v) < b['lo'] or float(v) > b['hi']:
                    clipped.append('%s=%r->[%s,%s]' % (k, v, b['lo'], b['hi']))
        x = space.encode(kn)
        dec = space.decode(x)
        rounded = [k for k in kn if k in searched
                   and not _same(kn[k], dec[k], space.spec['knobs'][k]['type'])]
        out.append({'name': name, 'note': note, 'knobs_in': kn, 'knobs': dec, 'x': x,
                    'dropped': dropped, 'clipped': clipped, 'rounded': rounded})
    return out


def report_inject(inj, space):
    print('inject: %d seed individual(s), encoded into the %d searched dims' % (len(inj), space.n))
    bad = 0
    for e in inj:
        deltas = {k: v for k, v in e['knobs'].items()
                  if not _same(v, space.defaults[k], space.spec['knobs'][k]['type'])}
        print('  %-4s %2d non-default knob(s): %s'
              % (e['name'], len(deltas), json.dumps(deltas, sort_keys=True)[:160]))
        if e['note']:
            print('       note: %s' % e['note'][:120])
        if e['clipped']:
            bad += 1
            print('       CLIPPED to bounds: %s' % ', '.join(e['clipped']))
        if e['rounded']:
            print('       rounded onto the int grid: %s' % ', '.join(e['rounded']))
        if e['dropped']:
            print('       NOT IN --dims, ignored (stays default): %s' % ', '.join(e['dropped']))
        if min(e['x']) < 0.0 or max(e['x']) > 1.0:
            bad += 1
            print('       OUT OF [0,1] AFTER ENCODE - cma would reject it')
    print('inject check: %s' % ('all individuals inside bounds, nothing clipped' if bad == 0
                                else '%d individual(s) hit a bound' % bad))
    return bad == 0


def score(space, x, args, gen, idx, pool=None, seeds=None, tag='cma'):
    """一个候选: decode -> evaluate -> 记一行 -> 返回 (F, result)"""
    kn = space.decode(x)
    t0 = time.time()
    r = EV.evaluate(kn, procs=args.procs, mirror=False, seeds=seeds, pool=pool, **opp_args(args))
    F = r['summary']['F']
    log_line({'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'tag': tag, 'gen': gen, 'i': idx,
              'F': F, 'R1': r['summary']['R1']['mean_dd'], 'R2': r['summary']['R2']['mean_dd'],
              'd_wins': r['summary']['d_wins_total'], 'd_me': r['summary']['d_me_total'],
              'seeds': list(seeds or EV.DEFAULT_SEEDS), 'opps': r['meta']['r2_opponents'],
              'tapes': r['meta']['use_tapes'], 'dims': list(space.names),
              'w': [r['summary']['weights']['R1'], r['summary']['weights']['R2']],
              'secs': time.time() - t0,
              'x': [round(float(v), 6) for v in x], 'knobs': kn}, args.log)
    return F, r


# ---------------------------------------------------------------- 模式

def check_shipped(space):
    """knobs.json 的 default 必须 == dev/vN22a.py 的出厂 _P —— 否则「F(default)==0」这条自检是假的
    (向量原点会悄悄变成一个真候选)。直接 import vN22a(它只 import math, 不需要 kagsim)。"""
    import importlib.util
    p = os.path.join(EV.DEV, EV.PARENT)
    spec = importlib.util.spec_from_file_location('shipped_parent', p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    miss = [n for n in space.all_names if n not in m._P]
    diff = [(n, space.defaults[n], m._P[n]) for n in space.all_names
            if n in m._P and not _same(space.defaults[n], m._P[n], space.spec['knobs'][n]['type'])]
    print('shipped-_P check: %d/%d knobs match %s (md5 %s)%s' % (
        len(space.all_names) - len(miss) - len(diff), len(space.all_names), EV.PARENT,
        EV.file_md5(p)[:12], '' if not (miss or diff) else '   PROBLEM'))
    for n in miss:
        print('   %-18s not in _P at all' % n)
    for n, a, b in diff:
        print('   %-18s knobs.json=%r  shipped=%r' % (n, a, b))
    assert not miss and not diff, 'knobs.json 的 default 与出厂 _P 不一致, 先对齐再谈搜索'


def dry_run(space, args):
    """编解码往返 + F(default) 必须恰好 0(候选与父版本同一份代码 ⇒ 逐局同值)"""
    check_shipped(space)
    d0 = dict(space.defaults)
    x0 = space.x0()
    d1 = space.decode(x0)
    bad = [n for n in space.all_names if not _same(d0[n], d1[n], space.spec['knobs'][n]['type'])]
    print('round-trip: %d/%d knobs exact (%d searched, %d pinned at default)%s' % (
        len(space.all_names) - len(bad), len(space.all_names), space.n, len(space.fixed),
        '' if not bad else '   MISMATCH: %s' % bad))
    for n in bad:
        print('   %-18s default=%r decoded=%r' % (n, d0[n], d1[n]))
    assert not bad, 'encode/decode 往返不闭合, 先修这个再谈搜索'

    inj_ok = True
    if args.inject:
        print('-' * 96)
        inj = load_inject(args.inject, space)
        inj_ok = report_inject(inj, space)
        print('-' * 96)

    print('evaluating the default vector (paired against the same code) ...')
    t0 = time.time()
    r = EV.evaluate(d1, procs=args.procs, mirror=args.mirror, seeds=None, **opp_args(args))
    EV.report(r)
    F = r['summary']['F']
    ok = (F == 0.0)
    print('\nF(default) = %r   -> %s' % (F, 'PASS (exactly zero, as a self-pairing must be)'
                                         if ok else 'FAIL: self-pairing is not zero, the harness is nondeterministic'))
    print('weights actually used: R1 %.3f / R2 %.3f (asked w1=%s w2=%s)'
          % (r['summary']['weights']['R1'], r['summary']['weights']['R2'], args.w1, args.w2))
    print('dry-run wall %.1fs' % (time.time() - t0))
    log_line({'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'tag': 'dry-run', 'gen': -1, 'i': -1,
              'F': F, 'R1': r['summary']['R1']['mean_dd'], 'R2': r['summary']['R2']['mean_dd'],
              'd_wins': r['summary']['d_wins_total'], 'd_me': r['summary']['d_me_total'],
              'seeds': list(EV.DEFAULT_SEEDS), 'opps': r['meta']['r2_opponents'],
              'tapes': r['meta']['use_tapes'], 'dims': list(space.names),
              'w': [r['summary']['weights']['R1'], r['summary']['weights']['R2']],
              'secs': time.time() - t0,
              'x': [round(float(v), 6) for v in x0], 'knobs': d1}, args.log)
    return 0 if (ok and inj_ok) else 1


def _same(a, b, typ):
    return int(a) == int(b) if typ == 'int' else abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)))


def plan(space, args):
    oa = opp_args(args)
    per = len(oa['opps']) * args.towns_per_gen * 2 + (12 if oa['use_tapes'] else 0)
    print('space        : %d of %d knobs searched (%s int / %s float); %d pinned at default'
          % (space.n, len(space.all_names), sum(1 for k in space.k if k['type'] == 'int'),
             sum(1 for k in space.k if k['type'] == 'float'), len(space.fixed)))
    if space.n != len(space.all_names):
        print('  --dims     : %s' % ','.join(space.names))
    print('population   : %d   generations: %d   -> %d candidates, %d games (%d/candidate)'
          % (args.pop, args.gens, args.pop * args.gens, args.pop * args.gens * per, per))
    tw = towns(0, args.towns_per_gen, args.rotate)
    print('towns/gen    : %d of %d (rotate %d/gen -> %s)  gen0 = %s'
          % (args.towns_per_gen, len(TOWN_POOL), args.rotate,
             'FIXED town pool, every generation identical' if not args.rotate else 'shifting window',
             ','.join(str(s) for s in tw)))
    print('sigma0       : %.3f (normalised units)   seed: %d' % (args.sigma, args.seed))
    _s = args.w1 + args.w2
    print('fitness      : F = %.3f*mean d(R2 publics) + %.3f*mean d(R1 tapes), paired vs %s'
          % (args.w2 / _s, args.w1 / _s, EV.PARENT))
    print('  R2 opps    : %s' % (','.join(x[:-3] for x in oa['opps']) or '(none)'))
    print('  R1 tapes   : %s' % ('12' if oa['use_tapes'] else 'off'))
    print('inject       : %s' % (args.inject or '(none)'))
    print('mirror       : veto only, run once on the incumbent at the end (--mirror-final)')
    print('log          : %s' % args.log)
    print('holdout      : seeds >= %d are refused by eval_vec' % EV.HOLDOUT_FLOOR)


def run_cma(space, args):
    """⛔真跑。骨架已完整, 但只有 --go 才会走到这里, 且需要 USER 明示开工。"""
    import cma
    import multiprocessing as mp
    es = cma.CMAEvolutionStrategy(space.x0(), args.sigma,
                                  {'bounds': [0, 1], 'popsize': args.pop, 'seed': args.seed,
                                   'verbose': -9, 'maxiter': args.gens})
    if args.inject:
        inj = load_inject(args.inject, space)
        report_inject(inj, space)
        # 只在第一次 ask 之前注入一次 —— 这些是【初始种子个体】, 不是每代都塞
        es.inject([list(e['x']) for e in inj])
        print('injected %d seed individual(s) into generation 0' % len(inj))
    pool = mp.Pool(args.procs, maxtasksperchild=args.maxtasks) if args.procs > 1 else None
    best = (float('-inf'), None, None)
    try:
        for gen in range(args.gens):
            if es.stop():
                break
            sd = towns(gen, args.towns_per_gen, args.rotate)
            xs = es.ask()
            fs = []
            for i, x in enumerate(xs):
                F, r = score(space, x, args, gen, i, pool=pool, seeds=sd)
                fs.append(-F)
                if F > best[0]:
                    best = (F, list(x), space.decode(x))
            es.tell(xs, fs)
            print('gen %2d  towns %s  best-so-far F=%+.0f  gen-best F=%+.0f'
                  % (gen, ','.join(str(s) for s in sd), best[0], -min(fs)))
        if best[1] is not None:
            print('\nincumbent F=%+.0f  %s' % (best[0], json.dumps(best[2], sort_keys=True)))
            if args.mirror_final:
                # 确认段: 对手池回到全集(含 pk58) + 镜像否决, 与搜索段的 --opps 无关
                r = EV.evaluate(best[2], procs=args.procs, mirror=True, pool=pool,
                                opps=EV.R2_OPPS, use_tapes=True)
                EV.report(r)
    finally:
        if pool is not None:
            pool.close()
            pool.join()


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description='CMA-ES over vN22a plan knobs (skeleton)')
    ap.add_argument('--dry-run', action='store_true', help='encode/decode round trip + evaluate the default vector once (F must be exactly 0)')
    ap.add_argument('--plan', action='store_true', help='print the budget/towns/parameters and exit')
    ap.add_argument('--go', action='store_true', help='actually run generations (needs an explicit go-ahead)')
    ap.add_argument('--gens', type=int, default=20)
    ap.add_argument('--pop', type=int, default=24)
    ap.add_argument('--sigma', type=float, default=0.25, help='sigma0 in normalised [0,1] units')
    ap.add_argument('--seed', type=int, default=20260906)
    ap.add_argument('--procs', type=int, default=12)
    ap.add_argument('--maxtasks', type=int, default=400)
    ap.add_argument('--dims', default=None,
                    help='comma list of knob names to optimise; the rest stay pinned at their shipped default '
                         '(e.g. --dims straw_cap,wheat_cap,hands_late,...). default: all knobs')
    ap.add_argument('--opps', default=','.join(EV.R2_OPPS),
                    help='R2 opponents for the search stage (default %(default)s; cheap stage: v48_agent.py,v_ik.py)')
    ap.add_argument('--tapes', action=argparse.BooleanOptionalAction, default=True,
                    help='include R1, the 12 ladder tapes (--no-tapes to skip)')
    ap.add_argument('--towns-per-gen', type=int, default=6)
    ap.add_argument('--rotate', type=int, default=0,
                    help='shift the town window by N towns per generation; 0 (default) = FIXED town pool')
    ap.add_argument('--inject', default=None,
                    help='JSON file of seed individuals injected as initial solutions via cma es.inject()')
    ap.add_argument('--w1', type=float, default=0.5, help='relative weight of R1 (tapes) in F (default 0.5)')
    ap.add_argument('--w2', type=float, default=0.5, help='relative weight of R2 (publics) in F (default 0.5)')
    ap.add_argument('--mirror', action='store_true', help='dry-run only: also run R3')
    ap.add_argument('--mirror-final', action='store_true')
    ap.add_argument('--knobs', default=KNOBS_PATH)
    ap.add_argument('--log', default=LOG_PATH)
    a = ap.parse_args(argv)

    dims = [x.strip() for x in a.dims.split(',') if x.strip()] if a.dims else None
    space = Space(a.knobs, dims=dims)
    if a.dry_run:
        return dry_run(space, a)
    if a.plan or not a.go:
        plan(space, a)
        if not a.plan:
            print('\n(nothing run: pass --dry-run to self-check, or --go to start generations)')
        return 0
    run_cma(space, a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
