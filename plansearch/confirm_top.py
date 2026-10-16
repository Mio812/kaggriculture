# -*- coding: utf-8 -*-
"""plansearch/confirm_top.py — 搜索出来的候选的【确认层】(0906 分析侧修订版规格)

搜索层(cma_driver + eval_vec)在 6 城 × 2 公开 + 12 带上打分, 那是**训练块**的分数;
本文件是独立的确认仪器, 三把尺各报各的, 再按**预注册**的四条闸判 PASS/FAIL。

尺:
  PRIMARY   **搜索没见过**的标定池 ladder_opp_tapes_new/(22 条)× 双席 = 44 局, 与 vN22a 配对。
            两个子群分开报: r5 血统镜像(文件名带 `_765581`, 11 条)vs 其他血统(11 条), 外加合并。
            带永远只在自己录制的那座城跑(带 = 该 seed 的开环序列, 换城非法);席位可换(带对手盲)。
  CONTINUITY 老的 12 条带 × 双席 = 24 局, 只作**延续性**参照, ⛔不参与判闸
            (它是搜索层 R1 用过的池 ⇒ 已被搜索见过, 不能再当独立判据)
  SECONDARY 验证块公开家族: VAL_N 城 × (v48 / ik / pk58) × 双席 ≈ 402 局, 同样配对
  MIRROR    候选 vs vN22a 本尊, MIRROR_N 城 × 双席 = 48 局, 只当否决闸

预注册 PASS 规则(四条全过才 PASS, 否则点名是哪条挂的):
  ① 带 mean Δ钱差 >= +2,000
  ② 带 配对正 >= 60%(>= 15/24)
  ③ 公开 mean Δ钱差 >= 0 且 SE < 1,000
  ④ 镜像 mean >= -SE

⚠️⚠️ 已实测的口径缺陷, 报告里必须一起看(0906 实测):
  **老池 12 条带里 10 条换席后逐局同值**;验证块公开 **201 个城单位里 103 个换席同值**。
  两个 agent 的行为都不看席号 + 引擎两席对称 ⇒ 换席 = 镜像重放, 不是一局新样本。
  后果:
    · 闸② 的分母是虚的, 计数按 2 步跳(老池阈值 15 实际等于 16), 不是「N 局的 60%」;
    · 按逐局行算的 SE 比真 SE 小最多 ~√2 ⇒ 闸③ 的「SE < 1,000」精度是被 n 灌出来的。
  ⛔本文件**不**擅自改预注册规则:闸就按预注册原样判(逐局口径)。但每把尺同时印一块
  【单位级】面板(同一条带/同一座城的两席先平均成一个观测)+ 实测重复率, 供分析侧决定
  要不要改口径 —— 改不改是协调员/USER 的事。

用法:
  python confirm_top.py --default                        # 自配对自检: 四把尺 Δ 必须全 0
  python confirm_top.py --log log_night1.jsonl --topk 5 --last-gens 5
  python confirm_top.py --overrides '{"wheat_cap":30}' --tag manual
"""
import argparse
import json
import math
import os
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eval_vec as EV                                     # noqa: E402

# 验证块: 与搜索城池(cma_driver.TOWN_POOL = 1510000..1600000)不相交, 且恒 < 2510000 留出块
VAL_SEED0 = 1610000
VAL_STRIDE = 37
VAL_N = 67
MIRROR_N = 24
VAL_OPPS = ('v48_agent.py', 'v_ik.py', 'v_pk58.py')
# 两个标定池。PRIMARY = 搜索没见过的新池;CONTINUITY = 搜索层 R1 用的老池, 只作延续性参照。
TAPES_OLD = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/'
TAPES_NEW = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new/'
MIRROR_MARK = '_765581'          # 文件名带它 = r5 血统镜像
# ⛔独立缓存文件:搜索进程正在读写 parent_cache.json, 两边并发 read-modify-write 会互相吞条目
CACHE_PATH = os.path.join(HERE, 'confirm_parent_cache.json')
OUT_DEFAULT = os.path.join(HERE, 'confirm_results.jsonl')

# 预注册门槛
G_TAPE_MEAN = 2000.0
G_TAPE_POSFRAC = 0.60
G_PUB_MEAN = 0.0
G_PUB_SE = 1000.0


def val_seeds(n=VAL_N, seed0=VAL_SEED0, stride=VAL_STRIDE):
    """⚠️验证块的位置是我选的, 不是继承来的: 协调员说「as before」但没给块号。
    取 1610000 + 37i —— 与搜索城池(cma_driver.TOWN_POOL = 1510000..1600000, 步长 10000)不相交,
    且整块 < 2510000 留出块。若分析侧原来的块不是这个, 用 --val-seed0/--val-stride 指过去,
    否则「验证块」这四个字在两边指的不是同一批城。"""
    s = [seed0 + i * stride for i in range(n)]
    assert max(s) < EV.HOLDOUT_FLOOR, '⛔验证块撞进留出块 %d' % EV.HOLDOUT_FLOOR
    return s


# ---------------------------------------------------------------- 统计

def _wins(d):
    return sum(1.0 if x > 0 else (0.5 if x == 0 else 0.0) for x in d)


def agg(rows, unit_key=None):
    """rows = [{'dd','cand_diff','par_diff','cand_me','par_me',...}]
    unit_key=None ⇒ 逐局;给了函数 ⇒ 先把同一个单位内的多局平均成一个观测再统计。"""
    if unit_key is not None:
        buck = {}
        for r in rows:
            buck.setdefault(unit_key(r), []).append(r)
        rows = [{'dd': st.mean(x['dd'] for x in v),
                 'cand_diff': st.mean(x['cand_diff'] for x in v),
                 'par_diff': st.mean(x['par_diff'] for x in v),
                 'cand_me': st.mean(x['cand_me'] for x in v),
                 'par_me': st.mean(x['par_me'] for x in v)} for v in buck.values()]
    n = len(rows)
    dd = [r['dd'] for r in rows]
    cd = [r['cand_diff'] for r in rows]
    pd = [r['par_diff'] for r in rows]
    return {'n': n,
            'mean_dd': st.mean(dd) if n else 0.0,
            'se_dd': (st.stdev(dd) / n ** 0.5) if n > 1 else 0.0,
            'paired_pos': sum(1 for x in dd if x > 0),
            'paired_neg': sum(1 for x in dd if x < 0),
            'paired_zero': sum(1 for x in dd if x == 0),
            'pos_frac': (sum(1 for x in dd if x > 0) / float(n)) if n else 0.0,
            'cand_wins': _wins(cd), 'par_wins': _wins(pd), 'd_wins': _wins(cd) - _wins(pd),
            'cand_me_mean': st.mean(r['cand_me'] for r in rows) if n else 0.0,
            'par_me_mean': st.mean(r['par_me'] for r in rows) if n else 0.0,
            'd_me': (st.mean(r['cand_me'] for r in rows) - st.mean(r['par_me'] for r in rows)) if n else 0.0}


def dup_audit(rows, unit_key):
    """同一单位内两席是否逐局同值 —— 量出「双席到底多了多少真信息」"""
    buck = {}
    for r in rows:
        buck.setdefault(unit_key(r), []).append(r)
    dup = tot = 0
    for v in buck.values():
        if len(v) == 2:
            tot += 1
            dup += 1 if (v[0]['cand_me'] == v[1]['cand_me'] and v[0]['cand_op'] == v[1]['cand_op']
                         and v[0]['par_me'] == v[1]['par_me'] and v[0]['par_op'] == v[1]['par_op']) else 0
    return dup, tot, len(rows) - dup           # 有效不同局数


# ---------------------------------------------------------------- 跑三把尺

def run_rulers(overrides, procs=4, cache_path=CACHE_PATH, val_n=VAL_N, mirror_n=MIRROR_N, pool=None,
               seed0=VAL_SEED0, stride=VAL_STRIDE, primary_dir=TAPES_NEW, cont_dir=TAPES_OLD):
    ovj = json.dumps(overrides, sort_keys=True) if overrides else ''
    vs = val_seeds(val_n, seed0, stride)
    ms = vs[:mirror_n]

    cand, par = [], []
    # PRIMARY: 搜索没见过的新池, 每条带只在自己那座城, 双席。label 加 'new/' 前缀免得跟老池串缓存键
    for label, path, seed in EV.tapes(primary_dir, label_prefix='new/'):
        for seat in (0, 1):
            cand.append(('P', 'cand', label, 'tape_agent.py', seed, seat, path, ovj))
            par.append(('P', 'par', label, 'tape_agent.py', seed, seat, path, ''))
    for label, path, seed in EV.tapes(cont_dir):                # CONTINUITY: 老 12 条, 不判闸
        for seat in (0, 1):
            cand.append(('C', 'cand', label, 'tape_agent.py', seed, seat, path, ovj))
            par.append(('C', 'par', label, 'tape_agent.py', seed, seat, path, ''))
    for opp in VAL_OPPS:                                        # SECONDARY: 验证块公开
        for seed in vs:
            for seat in (0, 1):
                cand.append(('S', 'cand', opp, opp, seed, seat, None, ovj))
                par.append(('S', 'par', opp, opp, seed, seat, None, ''))
    for seed in ms:                                             # MIRROR: 候选 vs 父本尊
        for seat in (0, 1):
            cand.append(('M', 'cand', EV.PARENT, EV.PARENT, seed, seat, None, ovj))

    pmd5 = EV.file_md5(os.path.join(EV.DEV, EV.PARENT))
    head, cache = EV.load_cache(cache_path, pmd5)
    miss = [j for j in par if EV._ckey(j) not in cache]
    t0 = time.time()
    res = EV._run(cand + miss, procs, pool=pool)
    wall = time.time() - t0
    for j in miss:
        cache[EV._ckey(j)] = list(res[tuple(j)[:6]])
    if miss:
        EV.save_cache(cache_path, head, cache)

    games = {'P': [], 'C': [], 'S': [], 'M': []}
    for j in cand:
        kind, _s, label, opp, seed, seat, _t, _o = j
        cme, cop = res[tuple(j)[:6]]
        row = {'kind': kind, 'opponent': label, 'seed': seed, 'seat': seat,
               'cand_me': cme, 'cand_op': cop, 'cand_diff': cme - cop}
        if kind == 'P':
            row['subgroup'] = 'r5-mirror' if MIRROR_MARK in label else 'other-lineage'
        if kind == 'M':
            row.update(par_me=cop, par_op=cme, par_diff=cop - cme, dd=row['cand_diff'])
        else:
            pme, pop = cache[EV._ckey((kind, 'par', label, opp, seed, seat, None, ''))]
            row.update(par_me=pme, par_op=pop, par_diff=pme - pop, dd=(cme - cop) - (pme - pop))
        games[kind].append(row)
    for k in games:
        games[k].sort(key=lambda r: (r['opponent'], r['seed'], r['seat']))
    return games, {'wall_s': wall, 'games_run': len(cand) + len(miss), 'cache_misses': len(miss),
                   'parent_md5': pmd5, 'val_seeds': [vs[0], vs[-1]], 'val_n': val_n,
                   'mirror_n': mirror_n, 'procs': procs,
                   'primary_dir': primary_dir, 'cont_dir': cont_dir}


# ---------------------------------------------------------------- 判决

def verdict(P, S, M):
    """预注册四闸, 原样判(逐局口径)。P = PRIMARY 池(搜索没见过的新带)"""
    need_pos = int(math.ceil(G_TAPE_POSFRAC * P['n']))
    c = [
        ('(1) primary tapes mean d >= +%.0f' % G_TAPE_MEAN, P['mean_dd'] >= G_TAPE_MEAN,
         '%+.0f' % P['mean_dd']),
        ('(2) primary tapes paired-pos >= %d%% (%d/%d)' % (G_TAPE_POSFRAC * 100, need_pos, P['n']),
         P['paired_pos'] >= need_pos, '%d/%d' % (P['paired_pos'], P['n'])),
        ('(3) publics mean d >= %.0f and SE < %.0f' % (G_PUB_MEAN, G_PUB_SE),
         (S['mean_dd'] >= G_PUB_MEAN) and (S['se_dd'] < G_PUB_SE),
         '%+.0f +- %.0f' % (S['mean_dd'], S['se_dd'])),
        ('(4) mirror mean >= -SE', M['mean_dd'] >= -M['se_dd'],
         '%+.0f vs -%.0f' % (M['mean_dd'], M['se_dd'])),
    ]
    return all(x[1] for x in c), c


def report(name, games, meta, search=None):
    P = agg(games['P']); C = agg(games['C']); S = agg(games['S']); M = agg(games['M'])
    Pmir = agg([r for r in games['P'] if r['subgroup'] == 'r5-mirror'])
    Poth = agg([r for r in games['P'] if r['subgroup'] == 'other-lineage'])
    Pu = agg(games['P'], unit_key=lambda r: r['opponent'])
    Cu = agg(games['C'], unit_key=lambda r: r['opponent'])
    Su = agg(games['S'], unit_key=lambda r: (r['opponent'], r['seed']))
    Mu = agg(games['M'], unit_key=lambda r: r['seed'])
    dupP = dup_audit(games['P'], lambda r: r['opponent'])
    dupC = dup_audit(games['C'], lambda r: r['opponent'])
    dupS = dup_audit(games['S'], lambda r: (r['opponent'], r['seed']))
    dupM = dup_audit(games['M'], lambda r: r['seed'])

    hdr = '%-34s %5s %11s %9s %10s %11s %11s %9s %8s'
    print('=' * 112)
    print('CANDIDATE %s   parent %s md5 %s   %d games in %.0fs (%d parent-cache misses, procs %d)'
          % (name, EV.PARENT, meta['parent_md5'][:12], meta['games_run'], meta['wall_s'],
             meta['cache_misses'], meta['procs']))
    print('primary tapes: %s   continuity tapes: %s'
          % (os.path.basename(meta['primary_dir'].rstrip('/')),
             os.path.basename(meta['cont_dir'].rstrip('/'))))
    if search:
        print('search layer: F=%s  F_R1(tapes)=%s  F_R2(publics)=%s  [%s]'
              % (_f(search.get('F')), _f(search.get('R1')), _f(search.get('R2')),
                 search.get('src', 'from log')))
    else:
        print('search layer: (not available)')
    print('-' * 112)
    print(hdr % ('ruler', 'n', 'mean d', 'SE', 'pos/n', 'cand $me', 'par $me', 'd $me', 'd wins'))
    for tag, a in (('PRIMARY new tapes (pooled)', P),
                   ('   sub: r5-mirror lineage', Pmir),
                   ('   sub: other lineages', Poth),
                   ('CONTINUITY old 12 tapes*', C),
                   ('SECONDARY publics (val block)', S),
                   ('MIRROR vs parent', M)):
        print(hdr % (tag, a['n'], '%+.0f' % a['mean_dd'], '%.0f' % a['se_dd'],
                     '%d/%d' % (a['paired_pos'], a['n']), '%.0f' % a['cand_me_mean'],
                     '%.0f' % a['par_me_mean'], '%+.0f' % a['d_me'], '%+.1f' % a['d_wins']))
    print('   * continuity only - the search already optimised on this pool, it does not gate')
    print('-' * 112)
    print('[unit-level panel] two seats of the same town/tape averaged into ONE observation first:')
    for tag, a, d in (('  PRIMARY per tape', Pu, dupP), ('  CONTINUITY per tape', Cu, dupC),
                      ('  SECONDARY per (opp,town)', Su, dupS), ('  MIRROR per town', Mu, dupM)):
        print(hdr % (tag, a['n'], '%+.0f' % a['mean_dd'], '%.0f' % a['se_dd'],
                     '%d/%d' % (a['paired_pos'], a['n']), '%.0f' % a['cand_me_mean'],
                     '%.0f' % a['par_me_mean'], '%+.0f' % a['d_me'], '%+.1f' % a['d_wins']))
        print('%-34s seat-swap identical in %d/%d units -> %d distinct games of %d'
              % ('', d[0], d[1], d[2], a['n'] * 2))
    print('-' * 112)
    ok, cl = verdict(P, S, M)
    print('PRE-REGISTERED RULE (judged per-game on the PRIMARY pool, exactly as written):')
    for txt, good, num in cl:
        print('   %-46s %-22s %s' % (txt, num, 'pass' if good else 'FAIL'))
    fails = [t for t, g, _ in cl if not g]
    print('VERDICT: %s%s' % ('PASS' if ok else 'FAIL', '' if ok else '  (failing: %s)' % '; '.join(fails)))
    print('=' * 112)
    return {'name': name,
            'per_game': {'P': P, 'P_r5mirror': Pmir, 'P_other': Poth, 'C': C, 'S': S, 'M': M},
            'per_unit': {'P': Pu, 'C': Cu, 'S': Su, 'M': Mu},
            'seat_dup': {'P': dupP, 'C': dupC, 'S': dupS, 'M': dupM},
            'pass': ok, 'clauses': [{'text': t, 'ok': g, 'value': v} for t, g, v in cl],
            'search': search, 'meta': meta}


def _f(v):
    return '%+.0f' % v if isinstance(v, (int, float)) else 'n/a'


# ---------------------------------------------------------------- 候选挑选

def pick(log_path, topk, last_gens, extra_r1=3):
    rows = []
    with open(log_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if r.get('tag') == 'cma' and isinstance(r.get('F'), (int, float)):
                rows.append(r)
    assert rows, '⛔日志里没有 tag=cma 的候选: %s' % log_path
    gens = sorted({r['gen'] for r in rows})
    keep = set(gens[-last_gens:]) if last_gens else set(gens)
    pool = [r for r in rows if r['gen'] in keep]
    byF = sorted(pool, key=lambda r: -r['F'])[:topk]
    byR1 = sorted([r for r in pool if isinstance(r.get('R1'), (int, float))],
                  key=lambda r: -r['R1'])[:extra_r1]
    out, seen = [], set()
    for src, lst in (('topF', byF), ('topR1', byR1)):
        for r in lst:
            k = json.dumps(r['knobs'], sort_keys=True)
            if k in seen:
                for o in out:
                    if o['key'] == k and src not in o['why']:
                        o['why'].append(src)
                continue
            seen.add(k)
            out.append({'key': k, 'why': [src], 'row': r,
                        'name': 'g%d.i%d' % (r['gen'], r['i'])})
    print('log %s: %d cma rows, gens %d..%d, last %d gens -> pool %d; selected %d '
          '(top-%d by F + top-%d by R1, de-duplicated)'
          % (os.path.basename(log_path), len(rows), gens[0], gens[-1], last_gens, len(pool),
             len(out), topk, extra_r1))
    for o in out:
        r = o['row']
        print('   %-10s %-12s F=%+9.0f  R1=%+9.0f  R2=%+9.0f' % (
            o['name'], '+'.join(o['why']), r['F'], r.get('R1', float('nan')), r.get('R2', float('nan'))))
    return out


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description='confirmation layer for plan-knob candidates')
    ap.add_argument('--log', default=os.path.join(HERE, 'log_night1.jsonl'))
    ap.add_argument('--topk', type=int, default=5)
    ap.add_argument('--last-gens', type=int, default=5)
    ap.add_argument('--top-r1', type=int, default=3)
    ap.add_argument('--default', action='store_true',
                    help='self-check on the shipped default vector; every ruler must give exactly 0')
    ap.add_argument('--overrides', default=None, help='confirm one explicit override dict')
    ap.add_argument('--tag', default='manual')
    ap.add_argument('--procs', type=int, default=4)
    ap.add_argument('--tapes-dir', default=TAPES_OLD,
                    help='CONTINUITY tape pool, the one the search层 already used (default %(default)s)')
    ap.add_argument('--primary-tapes-dir', default=TAPES_NEW,
                    help='PRIMARY tape pool, search-unseen; this is the one the pre-registered '
                         'clauses (1)/(2) are judged on (default %(default)s)')
    ap.add_argument('--val-towns', type=int, default=VAL_N)
    ap.add_argument('--val-seed0', type=int, default=VAL_SEED0,
                    help='first seed of the validation block (default %(default)d; disjoint from the '
                         'search town pool and below the 2510000 holdout floor)')
    ap.add_argument('--val-stride', type=int, default=VAL_STRIDE)
    ap.add_argument('--mirror-towns', type=int, default=MIRROR_N)
    ap.add_argument('--cache', default=CACHE_PATH)
    ap.add_argument('--out', default=OUT_DEFAULT)
    ap.add_argument('--no-search-recompute', action='store_true',
                    help='skip recomputing F_R1/F_R2 when the candidate has no log entry')
    a = ap.parse_args(argv)

    if a.default:
        cands = [{'name': 'DEFAULT(shipped)', 'row': None,
                  'knobs': EV.load_knob_defaults(), 'why': ['self-check']}]
    elif a.overrides:
        cands = [{'name': a.tag, 'row': None, 'knobs': json.loads(a.overrides), 'why': ['manual']}]
    else:
        sel = pick(a.log, a.topk, a.last_gens, a.top_r1)
        cands = [{'name': o['name'], 'row': o['row'], 'knobs': o['row']['knobs'], 'why': o['why']}
                 for o in sel]
        print()

    results = []
    for c in cands:
        if c['row'] is not None:
            search = {'F': c['row'].get('F'), 'R1': c['row'].get('R1'), 'R2': c['row'].get('R2'),
                      'src': 'from log %s' % os.path.basename(a.log)}
        elif a.no_search_recompute:
            search = None
        else:                                   # 日志里没有 ⇒ 用搜索层同口径现算一遍
            # ⛔缓存也走 confirm 自己的文件: 搜索进程正在写 parent_cache.json, 不去碰它
            r = EV.evaluate(c['knobs'], procs=a.procs, opps=list(EV.SEARCH_OPPS), use_tapes=True,
                            cache_path=a.cache)
            search = {'F': r['summary']['F'], 'R1': r['summary']['R1']['mean_dd'],
                      'R2': r['summary']['R2']['mean_dd'], 'src': 'recomputed (search-layer ruler)'}
        games, meta = run_rulers(c['knobs'], procs=a.procs, cache_path=a.cache,
                                 val_n=a.val_towns, mirror_n=a.mirror_towns,
                                 seed0=a.val_seed0, stride=a.val_stride,
                                 primary_dir=a.primary_tapes_dir, cont_dir=a.tapes_dir)
        out = report(c['name'], games, meta, search)
        out['why'] = c['why']
        out['knobs'] = c['knobs']
        results.append(out)

    if a.default:
        P, C, S = (results[0]['per_game'][k] for k in ('P', 'C', 'S'))
        Mu = results[0]['per_unit']['M']
        Mg = results[0]['per_game']['M']
        # P/S 是【配对】尺: 候选与父是同一份代码 ⇒ 逐局 dd 必须恒 0(mean/SE/正数全 0)。
        # M 是【对局】尺, 没有缓存的父基线, dd = 生钱差本身: 父打父在一座城的两席上是反对称的
        # (席 0 赢多少, 席 1 就输多少), 所以逐局 dd != 0 是对的, 该恒 0 的是【每座城两席的均值】。
        def _z(x):
            return x['mean_dd'] == 0.0 and x['se_dd'] == 0.0 and x['paired_pos'] == 0
        okP, okC, okS = _z(P), _z(C), _z(S)
        okM = _z(Mu)
        zero = okP and okC and okS and okM
        print('\nSELF-CHECK on the default vector: %s'
              % ('PASS - every ruler is exactly 0 (paired with itself)' if zero
                 else 'FAIL - a self-pairing moved; the harness is nondeterministic'))
        for lab, x, good in (('PRIMARY   (per game)', P, okP), ('CONTINUITY(per game)', C, okC),
                             ('SECONDARY (per game)', S, okS)):
            print('   %-26s mean %+0.6f  SE %.6f  paired-positive %d/%d   %s'
                  % (lab, x['mean_dd'], x['se_dd'], x['paired_pos'], x['n'], 'ok' if good else 'FAIL'))
        print('   %-26s mean %+0.6f  SE %.6f  paired-positive %d/%d   %s'
              % ('MIRROR    (per town)', Mu['mean_dd'], Mu['se_dd'], Mu['paired_pos'], Mu['n'],
                 'ok' if okM else 'FAIL'))
        print('   %-26s mean %+0.6f  SE %.6f  -- per-game SE is nonzero BY DESIGN here:'
              % ('MIRROR    (per game)', Mg['mean_dd'], Mg['se_dd']))
        print('   %-26s parent-vs-parent is antisymmetric across the two seats, so it cancels'
              % '')
        print('   %-26s within a town, not within a game.' % '')
    if a.out:
        with open(a.out, 'a', encoding='utf-8') as f:
            for r in results:
                f.write(json.dumps(r, sort_keys=True) + '\n')
        print('appended %d result(s) to %s' % (len(results), a.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
