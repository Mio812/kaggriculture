# -*- coding: utf-8 -*-
"""plansearch/eval_vec.py — 计划旋钮候选的【配对评估器】(PLANSEARCH_DESIGN §2 的适应度)

候选 = vN22a.py 本体 + `_P.update(overrides)`(⛔不改 dev/vN22a.py 一个字节)。
父版本 = vN22a.py 原样。两边逐局同种子/同席位/同对手配对。

三把尺(与 executor_lab/r1_tapes.py、executor_lab/r23_arena.py 同口径, 719 步, 真店):
  R1  12 条真实天梯录带(/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json), 我方席 0, 城 = 带自带 seed
  R2  反应式公开家族(默认 v48_agent / v_ik / v_pk58, `--opps` 可挑) × 6 城(1510000..1560000) × 双席
  R3  镜像(候选 vs 父版本) × 6 城 × 双席 = 12 局 —— 只在终选当否决闸(--mirror)

  F = 0.5 × mean(Δ钱差 R2) + 0.5 × mean(Δ钱差 R1),   Δ钱差 = (我−对)_候选 − (我−对)_父

两段式(0906 追加):**搜索段** `--opps v48_agent.py,v_ik.py` = 24 局公开 + 12 带 = 36 局/候选
(甩掉 5.0 s/局的 pk58, 单候选核秒 −34%);**确认段** 把 pk58 加回来跑满 48 局。
⚠️某把尺整个关掉时(`--no-tapes` 或空 `--opps`), 权重在剩下的尺上重新归一 —— 否则 F 会被凭空砍半、
两段分数不可比。实际权重永远显式报在 summary['weights'] 和打印行里。

父版本的局永不改变 ⇒ 缓存在 plansearch/parent_cache.json,键 = (对手, 种子, 席位) ⇒ 换 --opps/--seeds
只是命中/新增缓存条目, 不会失效已有条目。缓存头带 vN22a.py 的 md5 + 步数,不匹配自动重建。

纪律:种子恒 < 2510000(留出块终选前不碰);带的 seed 由带文件自带(真实天梯 ep 种子,
不属于任何搜索种子块,且必须原样使用否则带里的开店购买不合法)—— 这条在 _tape_jobs 里显式豁免。

用法:
  python eval_vec.py '{"wheat_cap": 34, "cap_cow": 12}' --procs 12
  python eval_vec.py '{...}' --opps v48_agent.py,v_ik.py --procs 12      # 搜索段(36 局)
  python eval_vec.py --overrides-file cand.json --mirror --out res.json  # 确认段 + 镜像否决
  python eval_vec.py '{}' --procs 12            # 自配对 ⇒ F 必须恰好 0.0
"""
import argparse
import glob
import hashlib
import json
import multiprocessing as mp
import os
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CPPSIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
PARENT = 'vN22a.py'
TAPE_DIR = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
CACHE_PATH = os.path.join(HERE, 'parent_cache.json')
KNOBS_PATH = os.path.join(HERE, 'knobs.json')

STEPS = 719
R2_OPPS = ('v48_agent.py', 'v_ik.py', 'v_pk58.py')       # 确认段的默认全集
SEARCH_OPPS = ('v48_agent.py', 'v_ik.py')                # 搜索段建议集(去掉最贵的 pk58)
DEFAULT_SEEDS = (1510000, 1520000, 1530000, 1540000, 1550000, 1560000)
HOLDOUT_FLOOR = 2510000
CACHE_VERSION = 1
# 单局实测核秒(冒烟 0906):用来把长任务排到池子前面, 否则 pk58 会吊在队尾
_COST = {'v_pk58.py': 5.0, 'vN22a.py': 2.4, 'v_ik.py': 1.6, 'v48_agent.py': 1.5, 'tape_agent.py': 1.3}


# ---------------------------------------------------------------- 基础

def file_md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def tapes(tape_dir=TAPE_DIR, label_prefix=''):
    """录带池: [(label, path, seed)]。默认 = 搜索层用的 12 条老带。

    label_prefix: 缓存键是 label|seed|seat, 两个池若出现同名文件就会撞键。当前两池文件名无交集
    (0906 实测 comm 为空), 但 confirm_top 仍给新池加 'new/' 前缀, 免得以后加池时静默串键。"""
    out = []
    for p in sorted(glob.glob(os.path.join(tape_dir, '*.json'))):
        with open(p) as f:
            d = json.load(f)
        out.append((label_prefix + os.path.basename(p), p, int(d['seed'])))
    return out


def load_knob_defaults(path=KNOBS_PATH):
    with open(path, encoding='utf-8') as f:
        spec = json.load(f)
    return {k: v['default'] for k, v in spec['knobs'].items()}


# ---------------------------------------------------------------- 一局

_ENV = {}


def _init_worker():
    """每个 worker 进程只做一次:装 sys.path + 导引擎。父进程从不 import kagsim。"""
    if _ENV:
        return
    if CPPSIM not in sys.path:
        sys.path.insert(0, CPPSIM)
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    import kagsim
    import grand_arena as GA
    _ENV['kagsim'] = kagsim
    _ENV['GA'] = GA


def _play(job):
    """job = (kind, side, label, opp, seed, seat, tape, ovj) -> (job, me, op)

    每局新鲜加载两侧模块(与 grand_arena.play 同法), 因此结果只依赖 (对手, 种子, 席位, overrides)。
    """
    kind, side, label, opp, seed, seat, tape, ovj = job
    _init_worker()
    kagsim = _ENV['kagsim']
    GA = _ENV['GA']
    if tape:
        os.environ['TAPE_FILE'] = tape          # ⛔必须在 load tape_agent 之前:它在 import 期读环境变量
    n0 = len(sys.path)
    try:
        a = GA.load_agent(os.path.join(DEV, PARENT), 'c')
        ov = json.loads(ovj) if ovj else {}
        if ov:
            a._P.update(ov)
        b = GA.load_agent(os.path.join(DEV, opp), 'o')
        g = kagsim.Game(seed)
        if seat == 0:
            for _ in range(STEPS):
                g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else:
            for _ in range(STEPS):
                g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
        f = g.observe(seat)['farms']
        return job, float(f[seat]['money']), float(f[1 - seat]['money'])
    except Exception as e:                       # 静默捕获必须开口
        sys.stderr.write('EVAL_VEC GAME FAILED %r: %s: %s\n' % (job, type(e).__name__, e))
        raise
    finally:
        if len(sys.path) > n0:                   # v_ik 每次加载都 insert 一次, 不清会无限长
            sys.path[:] = list(dict.fromkeys(sys.path))


# ---------------------------------------------------------------- 任务表

def build_jobs(overrides, seeds, mirror, opps=R2_OPPS, use_tapes=True, tape_seats=(0,),
               tape_dir=TAPE_DIR):
    """返回 (cand_jobs, parent_jobs)。parent_jobs 是 R1+R2 的父版本局(可缓存)。

    tape_seats: 带永远只在自己录制的那座城里跑(带 = 该 seed 的开环序列, 换城非法),
    但席位可换 —— 带对手盲, 换席不影响它发什么。⚠️默认恒 (0,), 不动搜索层口径;
    confirm_top.py 传 (0, 1)。⚠️实测 0906: 12 条带里 10 条换席逐局同值 ⇒ 双席只多 2 局真信息。
    """
    ovj = json.dumps(overrides, sort_keys=True) if overrides else ''
    cand, par = [], []
    if use_tapes:
        for label, path, seed in tapes(tape_dir):
            for tseat in tape_seats:
                cand.append(('R1', 'cand', label, 'tape_agent.py', seed, tseat, path, ovj))
                par.append(('R1', 'par', label, 'tape_agent.py', seed, tseat, path, ''))
    for opp in opps:
        for seed in seeds:
            for seat in (0, 1):
                cand.append(('R2', 'cand', opp, opp, seed, seat, None, ovj))
                par.append(('R2', 'par', opp, opp, seed, seat, None, ''))
    if mirror:
        for seed in seeds:
            for seat in (0, 1):
                cand.append(('R3', 'cand', PARENT, PARENT, seed, seat, None, ovj))
    return cand, par


def _ckey(job):
    return '%s|%d|%d' % (job[2], job[4], job[5])


# ---------------------------------------------------------------- 缓存

def load_cache(path, parent_md5, rebuild=False):
    head = {'version': CACHE_VERSION, 'parent': PARENT, 'parent_md5': parent_md5, 'steps': STEPS}
    if rebuild or not os.path.exists(path):
        return head, {}
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
    except Exception as e:
        sys.stderr.write('parent_cache unreadable (%s), rebuilding\n' % e)
        return head, {}
    if d.get('meta') != head:
        sys.stderr.write('parent_cache stale (meta %s != %s), rebuilding\n' % (d.get('meta'), head))
        return head, {}
    return head, d.get('games', {})


def save_cache(path, head, games):
    """落盘前先把磁盘上的现状并进来再写。

    ⚠️不并就会丢条目:搜索进程和 confirm 进程同时开着时, 两边都是「开局读一次 → 结束写全量」,
    后写的那个会把先写的那个新增的父局整片盖掉(read-modify-write 竞态)。父局是确定性的,
    同一个键两边算出来必然同值 ⇒ 直接取并集就是对的, 冲突不需要仲裁。
    (os.replace 本身是原子的, 挡的是「写到一半被读到」, 挡不住这个竞态。)"""
    merged = dict(games)
    try:
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            if d.get('meta') == head:
                for k, v in d.get('games', {}).items():
                    merged.setdefault(k, v)
    except Exception as e:
        sys.stderr.write('save_cache: could not merge existing %s (%s), writing ours only\n' % (path, e))
    tmp = '%s.tmp.%d' % (path, os.getpid())          # 各进程各自的临时名, 免得互相踩
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump({'meta': head, 'games': merged}, f, sort_keys=True)
    os.replace(tmp, path)
    return merged


# ---------------------------------------------------------------- 跑

def _run(jobs, procs, pool=None, maxtasks=400):
    if not jobs:
        return {}
    jobs = sorted(jobs, key=lambda j: -_COST.get(j[3], 2.0))   # 长任务先发, 收尾不吊队
    out = {}
    if procs <= 1 and pool is None:
        for j in jobs:
            _, me, op = _play(j)
            out[j[:6]] = (me, op)
        return out
    own = pool is None
    p = pool or mp.Pool(min(procs, len(jobs)), maxtasksperchild=maxtasks)
    try:
        for j, me, op in p.imap_unordered(_play, jobs, chunksize=1):
            out[tuple(j)[:6]] = (me, op)
    finally:
        if own:
            p.close()
            p.join()
    return out


def _wins(diffs):
    """胜(平局 0.5), 台账口径"""
    return sum(1.0 if d > 0 else (0.5 if d == 0 else 0.0) for d in diffs)


def _stat(rows):
    """rows = [{...}] 已带 cand_diff/par_diff/dd"""
    dd = [r['dd'] for r in rows]
    cd = [r['cand_diff'] for r in rows]
    pd = [r['par_diff'] for r in rows]
    n = len(rows)
    return {
        'n': n,
        'mean_dd': st.mean(dd) if n else 0.0,
        'se_dd': (st.stdev(dd) / n ** 0.5) if n > 1 else 0.0,
        'paired_pos': sum(1 for x in dd if x > 0),
        'paired_neg': sum(1 for x in dd if x < 0),
        'cand_wins': _wins(cd),
        'par_wins': _wins(pd),
        'd_wins': _wins(cd) - _wins(pd),
        'cand_diff_mean': st.mean(cd) if n else 0.0,
        'par_diff_mean': st.mean(pd) if n else 0.0,
        'cand_me_mean': st.mean(r['cand_me'] for r in rows) if n else 0.0,
        'par_me_mean': st.mean(r['par_me'] for r in rows) if n else 0.0,
        'd_me': (st.mean(r['cand_me'] for r in rows) - st.mean(r['par_me'] for r in rows)) if n else 0.0,
        'cand_op_mean': st.mean(r['cand_op'] for r in rows) if n else 0.0,
        'par_op_mean': st.mean(r['par_op'] for r in rows) if n else 0.0,
    }


def evaluate(overrides, procs=12, mirror=False, seeds=None, cache_path=CACHE_PATH,
             rebuild_cache=False, maxtasks=400, pool=None, verbose=False,
             opps=None, use_tapes=True, tape_seats=(0,), tape_dir=TAPE_DIR,
             w1=0.5, w2=0.5):
    """核心 API:返回 {'meta','games','summary'}。cma_driver 直接调它。

    opps       = R2 公开家族列表(None ⇒ R2_OPPS 全集);[] ⇒ 只跑带
    use_tapes  = 是否跑 R1 的 12 条带;False ⇒ 只跑公开家族
    tape_seats = 带跑哪些席位(默认 (0,) = 搜索层口径;confirm_top 用 (0,1))
    w1 / w2    = R1(带)/ R2(公开)在 F 里的权重, 默认 0.5/0.5。⚠️给的是【相对】权重:
                 关掉某把尺时会在剩下的尺上重新归一(见下), 所以 0.75/0.25 与 3/1 等价。
    """
    seeds = tuple(int(s) for s in (seeds if seeds is not None else DEFAULT_SEEDS))
    bad = [s for s in seeds if s >= HOLDOUT_FLOOR]
    assert not bad, '⛔留出块种子 %s(>= %d)只在终选用一次, 搜索期不许碰' % (bad, HOLDOUT_FLOOR)
    overrides = dict(overrides or {})
    opps = tuple(R2_OPPS if opps is None else opps)
    use_tapes = bool(use_tapes)
    assert opps or use_tapes, '⛔R1 与 R2 不能同时关掉, 那样没有适应度可算'
    missing = [o for o in opps if not os.path.exists(os.path.join(DEV, o))]
    assert not missing, '⛔dev/ 下没有这些对手: %s' % missing

    ppath = os.path.join(DEV, PARENT)
    pmd5 = file_md5(ppath)
    head, cache = load_cache(cache_path, pmd5, rebuild_cache)

    cand_jobs, par_jobs = build_jobs(overrides, seeds, mirror, opps, use_tapes, tape_seats, tape_dir)
    miss = [j for j in par_jobs if _ckey(j) not in cache]
    t0 = time.time()
    res = _run(cand_jobs + miss, procs, pool=pool, maxtasks=maxtasks)
    wall = time.time() - t0

    for j in miss:                                # 落缓存
        cache[_ckey(j)] = list(res[tuple(j)[:6]])
    if miss:
        save_cache(cache_path, head, cache)

    def par_of(j):
        return tuple(cache[_ckey(j)])

    games = {'R1': [], 'R2': [], 'R3': []}
    for j in cand_jobs:
        kind, _side, label, opp, seed, seat, _tape, _ov = j
        cme, cop = res[tuple(j)[:6]]
        row = {'kind': kind, 'opponent': label, 'seed': seed, 'seat': seat,
               'cand_me': cme, 'cand_op': cop, 'cand_diff': cme - cop}
        if kind == 'R3':
            row['par_me'] = cop                   # 镜像里"父版本"就是对面那一席
            row['par_op'] = cme
            row['par_diff'] = cop - cme
            row['dd'] = row['cand_diff']          # 镜像只当否决:直接看候选净钱差
        else:
            pme, pop = par_of((kind, 'par', label, opp, seed, seat, None, ''))
            row['par_me'] = pme
            row['par_op'] = pop
            row['par_diff'] = pme - pop
            row['dd'] = row['cand_diff'] - row['par_diff']
        games[kind].append(row)
    for k in games:
        games[k].sort(key=lambda r: (r['opponent'], r['seed'], r['seat']))

    s1 = _stat(games['R1'])
    s2 = _stat(games['R2'])
    by_opp = {}
    for opp in opps:
        rows = [r for r in games['R2'] if r['opponent'] == opp]
        if rows:
            by_opp[opp] = _stat(rows)
    s2['by_opponent'] = by_opp
    # 关掉一把尺时权重重新归一, 否则 F 会被凭空砍半 ⇒ 两段的分数不可比
    w1, w2 = (float(w1) if use_tapes else 0.0), (float(w2) if opps else 0.0)
    tot = w1 + w2
    assert tot > 0, '⛔还开着的尺上权重全是 0, 没有适应度可算(w1=%r w2=%r)' % (w1, w2)
    w1, w2 = w1 / tot, w2 / tot
    F = w2 * s2['mean_dd'] + w1 * s1['mean_dd']
    summary = {'F': F, 'R1': s1, 'R2': s2, 'weights': {'R1': w1, 'R2': w2}}
    if mirror:
        s3 = _stat(games['R3'])
        s3['veto_pass'] = bool(s3['mean_dd'] >= 0.0)
        summary['R3'] = s3
    summary['d_wins_total'] = s1['d_wins'] + s2['d_wins']
    summary['d_me_total'] = st.mean([r['cand_me'] - r['par_me'] for r in games['R1'] + games['R2']])

    return {
        'meta': {'parent': PARENT, 'parent_md5': pmd5, 'steps': STEPS, 'seeds': list(seeds),
                 'r2_opponents': list(opps), 'use_tapes': use_tapes, 'n_tapes': len(games['R1']),
                 'overrides': overrides, 'mirror': bool(mirror), 'procs': procs,
                 'games_run': len(cand_jobs) + len(miss), 'cache_misses': len(miss),
                 'wall_s': wall, 'per_game_s': wall / max(1, len(cand_jobs) + len(miss)),
                 'ts': time.strftime('%Y-%m-%d %H:%M:%S')},
        'games': games,
        'summary': summary,
    }


# ---------------------------------------------------------------- 打印

def report(r):
    m, s = r['meta'], r['summary']
    print('parent %s md5 %s  steps %d  seeds %s' % (m['parent'], m['parent_md5'][:12], m['steps'],
                                                    ','.join(str(x) for x in m['seeds'])))
    print('R2 opponents: %s   R1 tapes: %s   weights R1/R2 = %.2f/%.2f' % (
        ','.join(x[:-3] for x in m['r2_opponents']) or '(none)',
        ('%d' % m['n_tapes']) if m['use_tapes'] else 'off',
        s['weights']['R1'], s['weights']['R2']))
    print('overrides %s' % json.dumps(m['overrides'], sort_keys=True))
    print('ran %d games (%d were parent-cache misses) in %.1fs  = %.2fs/game  procs=%d'
          % (m['games_run'], m['cache_misses'], m['wall_s'], m['per_game_s'], m['procs']))
    print('-' * 108)
    hdr = '%-26s %4s %11s %9s %8s %11s %11s %9s %8s' % (
        'ruler', 'n', 'mean d(diff)', 'se', 'pos/n', 'cand $me', 'par $me', 'd $me', 'd wins')
    print(hdr)
    for tag in ('R1', 'R2', 'R3'):
        if tag not in s or not isinstance(s[tag], dict) or not s[tag].get('n'):
            continue
        a = s[tag]
        print('%-26s %4d %+11.0f %9.0f %5d/%-3d %11.0f %11.0f %+9.0f %+8.1f' % (
            {'R1': 'R1 tapes (seat 0)', 'R2': 'R2 reactive publics', 'R3': 'R3 mirror vs parent'}[tag],
            a['n'], a['mean_dd'], a['se_dd'], a['paired_pos'], a['n'],
            a['cand_me_mean'], a['par_me_mean'], a['d_me'],
            a['d_wins'] if tag != 'R3' else a['cand_wins'] - a['n'] / 2.0))
        if tag == 'R2':
            for opp, b in sorted(a['by_opponent'].items()):
                print('  %-24s %4d %+11.0f %9.0f %5d/%-3d %11.0f %11.0f %+9.0f %+8.1f' % (
                    opp[:-3], b['n'], b['mean_dd'], b['se_dd'], b['paired_pos'], b['n'],
                    b['cand_me_mean'], b['par_me_mean'], b['d_me'], b['d_wins']))
    print('-' * 108)
    print('F = %.2f*R2 + %.2f*R1 = %+.2f   d wins(R1+R2) = %+.1f   d our money = %+.0f'
          % (s['weights']['R2'], s['weights']['R1'], s['F'], s['d_wins_total'], s['d_me_total']))
    if 'R3' in s:
        print('mirror veto: %s (mean money-diff vs parent %+.0f +- %.0f, wins %.1f/%d)'
              % ('PASS' if s['R3']['veto_pass'] else 'FAIL', s['R3']['mean_dd'], s['R3']['se_dd'],
                 s['R3']['cand_wins'], s['R3']['n']))


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description='paired evaluator for vN22a plan-knob candidates')
    ap.add_argument('overrides', nargs='?', default=None, help='JSON dict of _P overrides, e.g. \'{"wheat_cap":34}\'')
    ap.add_argument('--overrides-file', default=None, help='read the override dict from a JSON file')
    ap.add_argument('--defaults', action='store_true', help='use the shipped defaults from knobs.json as the vector')
    ap.add_argument('--procs', type=int, default=12)
    ap.add_argument('--mirror', action='store_true', help='also run R3 (candidate vs parent, 12 games)')
    ap.add_argument('--opps', default=','.join(R2_OPPS),
                    help='comma list of R2 opponents in dev/ (default %(default)s; search stage: v48_agent.py,v_ik.py)')
    ap.add_argument('--tapes', action=argparse.BooleanOptionalAction, default=True,
                    help='run R1, the ladder tapes (--no-tapes to skip)')
    ap.add_argument('--tapes-dir', default=TAPE_DIR,
                    help='directory of the R1 tape pool (default %(default)s)')
    ap.add_argument('--w1', type=float, default=0.5, help='relative weight of R1 (tapes) in F (default 0.5)')
    ap.add_argument('--w2', type=float, default=0.5, help='relative weight of R2 (publics) in F (default 0.5)')
    ap.add_argument('--seeds', default=None, help='comma-separated R2/R3 seeds (default 1510000..1560000)')
    ap.add_argument('--cache', default=CACHE_PATH)
    ap.add_argument('--rebuild-cache', action='store_true')
    ap.add_argument('--maxtasks', type=int, default=400)
    ap.add_argument('--out', default=None, help='write the full result JSON here')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args(argv)

    if a.overrides_file:
        with open(a.overrides_file, encoding='utf-8') as f:
            ov = json.load(f)
    elif a.defaults:
        ov = load_knob_defaults()
    elif a.overrides:
        ov = json.loads(a.overrides)
    else:
        ov = {}
    seeds = [int(x) for x in a.seeds.split(',')] if a.seeds else None
    opps = [x.strip() for x in a.opps.split(',') if x.strip()]

    r = evaluate(ov, procs=a.procs, mirror=a.mirror, seeds=seeds, cache_path=a.cache,
                 rebuild_cache=a.rebuild_cache, maxtasks=a.maxtasks,
                 opps=opps, use_tapes=a.tapes, tape_dir=a.tapes_dir, w1=a.w1, w2=a.w2)
    if not a.quiet:
        report(r)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(r, f, indent=1, sort_keys=True)
        if not a.quiet:
            print('wrote %s' % a.out)
    return r


if __name__ == '__main__':
    main()
