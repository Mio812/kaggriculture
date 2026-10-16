# 尺子 v2(0904, USER:「先把尺子 v2 建起来」): 家族加权对手池(公开家族 >=60%) · 训练块/留出块分开 · 固定店 · 主指标 配对胜率(pp) 副指标 双方钱差 · 分家族 + 分城型报最差层 · 每项报 MDE(2.8×SE)
# 用法: python ruler_v2.py base.py cand1.py[,cand2,...] [--block train|holdout|both] [--seeds 48] [--pool full|public|tape] [--tag TAG]
# 环境: RV2_PROCS(默认 12)
import os, sys, json, time, statistics, collections
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA
DEV = GA.DEV; REP = '/mnt/d/kaggle/data/reports'; CACHE = '/mnt/d/kaggle/data/census/town_types.json'
PEERS = {'eco': ('v_eco.py', 0.25, 'peer'), 'vN12q': ('vN12q.py', 0.25, 'peer'), 'vN12t': ('vN12t.py', 0.25, 'peer'), 'vN12u': ('vN12u.py', 0.25, 'peer')}
FAMILIES = {'v48': ('v48_agent.py', 0.12, 'public'), 'r5': ('vF1_r5.py', 0.12, 'public'), 'pk58': ('v_pk58.py', 0.12, 'public'), 'ik': ('v_ik.py', 0.12, 'public'), 'hfx': ('v_hfx.py', 0.12, 'public'),
            'kenjo': ('vT_kenjo158.py', 0.10, 'tape'), 'iulian': ('vPK_iulian_s2821_99k.py', 0.10, 'tape'), 'dusta': ('vPK_dusta_s2878_106k.py', 0.10, 'tape'), 'zhyph': ('vPK_zhyph_s2772_103k.py', 0.10, 'tape')}
BLOCKS = {'train': 1510000, 'holdout': 2510000}
STRATA = {'berry>=3': lambda sh: sum(sh.count(x) for x in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')) >= 3,
          'dairy>=2': lambda sh: sh.count('PIZZA_SHOP') + sh.count('ICE_CREAM_SHOP') >= 2, 'yarn>=1': lambda sh: sh.count('YARN_STORE') >= 1,
          'tomato>=2': lambda sh: sh.count('PIZZA_SHOP') + sh.count('FARMERS_MARKET') >= 2, 'egg>=2': lambda sh: sh.count('BAKERY') + sh.count('BRUNCH_SPOT') >= 2}


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def town_shops(seed):
    import kagsim; kagsim.set_fixed_shops(True); g = kagsim.Game(seed); P = {'farmer': ['PASS'], 'hands': [], 'market': []}
    for _ in range(27 * 24 + 2): g.step(P, P)
    return list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])


def job(t):
    cand, fam, seed, seat = t
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        _all = dict(FAMILIES); _all.update(PEERS)
        me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, _all[fam][0]), seed, seat); return t, me, op, None
    except Exception as e:
        return t, 0.0, 0.0, str(e)[:80]


def mde(vals):
    if len(vals) < 2: return float('nan'), float('nan')
    se = statistics.pstdev(vals) / max(1, len(vals) - 1) ** 0.5; return se, 2.8 * se


def main():
    base = sys.argv[1]; cands = sys.argv[2].split(','); block = arg('--block', 'both'); N = int(arg('--seeds', 48)); pool_sel = arg('--pool', 'public')   # 0905 修正: 旧默认 full 让 PEERS(我方旧版本)拿到 0.50 权重, r5 仅 0.06 ⇒ 一半判决在打赢自己的祖先; tag = arg('--tag', time.strftime('%m%d_%H%M'))
    ALL = dict(FAMILIES); ALL.update(PEERS)
    fams = {k: v for k, v in ALL.items() if pool_sel == 'full' or v[2] == pool_sel or (pool_sel == 'band' and v[2] in ('peer', 'public'))}
    wsum = sum(v[1] for v in fams.values()); W = {k: v[1] / wsum for k, v in fams.items()}
    blocks = ['train', 'holdout'] if block == 'both' else [block]
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    seeds_by_block = {b: [BLOCKS[b] + 10000 * i for i in range(N)] for b in blocks}
    need = [s for b in blocks for s in seeds_by_block[b] if str(s) not in cache]
    if need:
        with mp.Pool(int(os.environ.get('RV2_PROCS', '12'))) as pool:
            for s, sh in zip(need, pool.map(town_shops, need)): cache[str(s)] = sh
        os.makedirs(os.path.dirname(CACHE), exist_ok=True); json.dump(cache, open(CACHE, 'w'))
    allc = [base] + [c for c in cands if c != base]
    for c in allc: assert os.path.exists(os.path.join(DEV, c)), c
    fams = {k: v for k, v in fams.items() if os.path.exists(os.path.join(DEV, v[0]))}
    wsum = sum(v[1] for v in fams.values()); W = {k: v[1] / wsum for k, v in fams.items()}
    t0 = time.time(); out = {'tag': tag, 'base': base, 'block': {}, 'families': list(fams), 'weights': W}
    for b in blocks:
        seeds = seeds_by_block[b]; jobs = [(c, f, s, seat) for c in allc for f in fams for s in seeds for seat in (0, 1)]
        with mp.Pool(int(os.environ.get('RV2_PROCS', '12'))) as pool: res = pool.map(job, jobs, chunksize=2)
        R = {}; errs = collections.Counter()
        for t, me, op, err in res:
            R[t] = (me, op)
            if err: errs[(t[0], t[1], err)] += 1
        for k, n in errs.items(): print('ERR', k, n)

        def per_seed(c, f, s):
            def _sc(a, b):
                return 1.0 if a > b else (0.5 if a == b else 0.0)
            ws = [_sc(R[(c, f, s, seat)][0], R[(c, f, s, seat)][1]) for seat in (0, 1)]
            ds = [R[(c, f, s, seat)][0] - R[(c, f, s, seat)][1] for seat in (0, 1)]
            return sum(ws) / 2, sum(ds) / 2
        print('\n==== 尺子 v2 [%s] 块 %s (种子 %d..+%d, 固定店, 双席) 基线 %s | 池 %s | %.0fs' % (tag, b, seeds[0], N, base, ','.join(fams), time.time() - t0))
        out['block'][b] = {}
        for c in allc[1:]:
            rows = []; famw = {}; famd = {}; strat = collections.defaultdict(lambda: {'w': 0.0, 'd': 0.0, 'wt': 0.0, 'seeds': set()})
            print('-- %s vs %s' % (c, base)); print('   家族      权重  基线得分%  候选得分%  Δ得分pp   SE    MDE  | Δ钱差   SE    MDE   | 更好种子   [得分: 胜1 平0.5]')
            for f in fams:
                dw = []; dd = []; wb = []; wc = []
                for s in seeds:
                    w0, d0 = per_seed(base, f, s); w1, d1 = per_seed(c, f, s); dw.append(w1 - w0); dd.append(d1 - d0); wb.append(w0); wc.append(w1)
                    for st, fn in STRATA.items():
                        if fn(cache[str(s)]):
                            S = strat[st]; S['w'] += W[f] * (w1 - w0); S['d'] += W[f] * (d1 - d0); S['wt'] += W[f]; S['seeds'].add(s)
                sew, mw = mde(dw); sed, md = mde(dd); famw[f] = 100 * statistics.mean(dw); famd[f] = statistics.mean(dd)
                rows.append({'family': f, 'w_base': 100 * statistics.mean(wb), 'w_cand': 100 * statistics.mean(wc), 'dwin_pp': famw[f], 'se_pp': 100 * sew, 'mde_pp': 100 * mw, 'ddiff': famd[f], 'se_d': sed, 'mde_d': md, 'better': sum(1 for x in dd if x > 0)})
                print('   %-8s %.2f  %6.1f  %6.1f  %+6.1f  %4.1f  %4.1f  | %+6.0f  %4.0f  %4.0f  | %d/%d' % (f, W[f], rows[-1]['w_base'], rows[-1]['w_cand'], famw[f], 100 * sew, 100 * mw, famd[f], sed, md, rows[-1]['better'], N))
            wt_w = sum(W[f] * famw[f] for f in fams); wt_d = sum(W[f] * famd[f] for f in fams)
            # 种子层加权向量: 先在同一种子内跨家族加权, 再对种子取 SD => 家族间相关性自动吸收
            _vw = [sum(W[f] * (per_seed(c, f, s)[0] - per_seed(base, f, s)[0]) for f in fams) for s in seeds]
            _vd = [sum(W[f] * (per_seed(c, f, s)[1] - per_seed(base, f, s)[1]) for f in fams) for s in seeds]
            wt_se = 100.0 * statistics.pstdev(_vw) / max(1, len(_vw) - 1) ** 0.5
            wt_se_d = statistics.pstdev(_vd) / max(1, len(_vd) - 1) ** 0.5
            _h = len(_vw) // 2
            _half = (100.0 * statistics.mean(_vw[:_h]), 100.0 * statistics.mean(_vw[_h:]))
            pub = [f for f in fams if fams[f][2] == 'public']; worst_pub = min(pub, key=lambda f: famw[f]) if pub else None
            nonneg_pub = sum(1 for f in pub if famw[f] >= 0)
            print('   加权 Δ胜 %+.1f pp | 种子层 SE %.2f (z=%.2f, MDE %.2f) | 加权 Δ钱差 %+.0f (SE %.0f) | 最差公开家族 %s %+.1f pp | 公开家族非负 %d/%d' % (
                wt_w, wt_se, wt_w / wt_se if wt_se else float('nan'), 2.8 * wt_se, wt_d, wt_se_d, worst_pub, famw[worst_pub] if worst_pub else float('nan'), nonneg_pub, len(pub)))
            print('   城折半自检: 前半 %+.2f pp / 后半 %+.2f pp (差 %+.2f, 城层方差读数)' % (_half[0], _half[1], _half[0] - _half[1]))
            print('   城型分层(加权 Δ胜pp / Δ钱差 / 种子数): ' + '  '.join('%s %+.1f/%+.0f/%d' % (st, 100 * S['w'] / max(1e-9, S['wt']), S['d'] / max(1e-9, S['wt']), len(S['seeds'])) for st, S in strat.items()))
            out['block'][b][c] = {'rows': rows, 'weighted_dwin_pp': wt_w, 'weighted_ddiff': wt_d,
                                  'wt_se_pp': wt_se, 'wt_se_ddiff': wt_se_d, 'per_seed_dwin': _vw, 'per_seed_ddiff': _vd, 'seeds': seeds, 'halves': _half, 'worst_public': worst_pub, 'nonneg_public': nonneg_pub,
                                  'strata': {st: {'dwin_pp': 100 * S['w'] / max(1e-9, S['wt']), 'ddiff': S['d'] / max(1e-9, S['wt']), 'n_seeds': len(S['seeds'])} for st, S in strat.items()}}
    os.makedirs(REP, exist_ok=True); json.dump(out, open(os.path.join(REP, 'ruler_v2_%s.json' % tag), 'w'), ensure_ascii=False, indent=1); print('json ->', os.path.join(REP, 'ruler_v2_%s.json' % tag))


if __name__ == '__main__':
    main()
