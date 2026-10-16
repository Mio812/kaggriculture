# 结构搜索 v2(0905, USER:「搜索要改进,不能盲目,面不能太窄」)
# 与旧搜索的区别:
#   1) 搜索对象 = 任务生成层的结构量 + 计划表(不是估值阈值), 面 = 逐日 7 列计划表 + 8 个结构旋钮
#   2) 两段判据: 先用「机制代理指标」粗筛(单局可算, 方差小), 再用尺子口径胜率复核 —— 避免在噪声里爬
#   3) 分块坐标下降: 把 30 天切成 5 个 6 天块, 每轮只动一个块(顶尖 agent 同款切法), 其余冻结
# 用法: python struct_search.py TAG [--rounds 5] [--pop 10] [--seeds 8] [--base vN15a.py]
import os, sys, json, re, random, time, collections
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'; os.makedirs(OUT, exist_ok=True)
SCREEN_OPPS = ['v_pk58.py', 'v48_agent.py']          # 粗筛: 2 个家族
RULER_OPPS = ['vN12q.py', 'vN12t.py', 'v_eco.py']      # 同档位(1000-1400 段): 给梯度; 0905 移除 vN12u(= 候选的直接父版本, 同源会奖励专克自家血统)
GUARD_OPPS = ['v48_agent.py', 'vF1_r5.py', 'v_pk58.py', 'v_ik.py', 'v_hfx.py']   # 公开家族: 只作防崩盘地板
KEYS = ('cow', 'sheep', 'goose', 'hands', 'wheat', 'straw', 'melon')
MONO = os.environ.get('SS_MONO', '0') == '1'   # 漏洞3: 单调约束默认关(顶尖 d24 后减羊, 硬单调会锁死该类策略)
BOUND = {'cow': (0, 12), 'sheep': (0, 14), 'goose': (0, 6), 'hands': (3, 13), 'wheat': (0, 45), 'straw': (0, 48), 'melon': (0, 16)}
# 结构旋钮(任务生成层): 名称 -> (下界, 上界, 步长 sigma)
STRUCT = {'wheat_w0_k': (0.0, 1.5, 0.35), 'plant_quota_k': (0.0, 1.0, 0.25), 'plant_quota_b': (0.0, 12.0, 3.0),
          'build_days': (0, 6, 2), 'wheat_water_k': (0.5, 4.0, 0.6), 'water_idle_k': (0.0, 1.5, 0.3),
          'fert_res': (0, 20, 4), 'straw_fert_val_k': (0.5, 2.0, 0.3),
          # 漏洞8: 任务构成(每类任务的估值倍率) —— 让搜索能直接改「单位小时花在哪」
          'tk_water': (0.4, 2.5, 0.35), 'tk_harv': (0.4, 2.5, 0.35), 'tk_fert': (0.4, 2.5, 0.35), 'tk_feed': (0.4, 2.5, 0.35),
          'tk_care': (0.4, 2.5, 0.35), 'tk_coll': (0.4, 2.5, 0.35), 'tk_dig': (0.4, 6.0, 0.8), 'tk_build': (0.4, 2.5, 0.35)}
DEFAULT_STRUCT = {'wheat_w0_k': 0.0, 'plant_quota_k': 0.0, 'plant_quota_b': 0.0, 'build_days': 0,
                  'wheat_water_k': 2.0, 'water_idle_k': 1.0, 'fert_res': 0, 'straw_fert_val_k': 1.0,
                  'tk_water': 1.0, 'tk_harv': 1.0, 'tk_fert': 1.0, 'tk_feed': 1.0, 'tk_care': 1.0, 'tk_coll': 1.0, 'tk_dig': 1.0, 'tk_build': 1.0}
ANCHOR = {0: (3, 3, 1, 7, 5, 34, 15), 3: (3, 8, 2, 7, 5, 34, 15), 6: (3, 8, 2, 9, 5, 34, 15),
          9: (3, 8, 3, 9, 26, 34, 15), 12: (3, 7, 4, 11, 26, 36, 15), 15: (3, 7, 5, 11, 26, 36, 15),
          18: (4, 10, 5, 11, 26, 36, 15), 21: (6, 10, 5, 11, 26, 36, 15), 24: (7, 10, 6, 11, 26, 38, 15),
          27: (7, 10, 6, 11, 26, 38, 15), 29: (7, 10, 6, 11, 26, 38, 15)}


def interp(a):
    days = sorted(a); out = {}
    for d in range(30):
        lo = max([x for x in days if x <= d], default=days[0]); hi = min([x for x in days if x >= d], default=days[-1])
        if lo == hi: out[d] = tuple(int(v) for v in a[lo]); continue
        f = (d - lo) / float(hi - lo)
        out[d] = tuple(int(round(a[lo][i] + f * (a[hi][i] - a[lo][i]))) for i in range(7))
    return out


def materialize(name, base, table, struct):
    src = open(os.path.join(DEV, base), encoding='utf-8').read()
    m = re.search(r'^_PT = \{\}$', src, flags=re.M); assert m
    src = src.replace(m.group(0), '_PT = ' + repr({d: list(v) for d, v in table.items()}))
    mP = re.search(r'^_P = (\{.*\})$', src, flags=re.M); P = eval(mP.group(1)); P.update(struct)
    src = src.replace(mP.group(0), '_P = ' + repr(P))
    open(os.path.join(DEV, '_%s.py' % name), 'w', encoding='utf-8').write(src)
    return '_%s.py' % name


def job(t):
    cand, opp, seed, seat, want_metrics = t
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        if not want_metrics:
            me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, opp), seed, seat)
            return cand, opp, seed, seat, me, op, None
        a = GA.load_agent(os.path.join(DEV, cand), 'a'); b = GA.load_agent(os.path.join(DEV, opp), 'b')
        g = kagsim.Game(seed); prod = fert = water = 0
        for si in range(719):
            o0, o1 = g.observe(0), g.observe(1); om = o0 if seat == 0 else o1
            d, h = si // 24, si % 24
            if h == 23:
                for row in om['farms'][seat]['tiles']:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                            age = d - tt.get('planted_day', d)
                            if age in (9, 11, 13, 15):
                                prod += 1; fert += 1 if tt.get('fertilized_until_day', -1) >= d else 0; water += 1 if tt.get('watered_today') else 0
            A = a.agent(o0) if seat == 0 else b.agent(o0); B = b.agent(o1) if seat == 0 else a.agent(o1)
            g.step(A, B)
        f = g.observe(0)['farms']; T = g.telemetry(seat)
        sold = T.get('sold_by_item', {})
        met = {'wheat': sold.get('WHEAT', 0), 'milk': sold.get('MILK', 0), 'straw': sold.get('STRAWBERRY', 0),
               'cover': (fert + water) / float(max(1, 2 * prod)), 'rev': T.get('sell_revenue', 0.0),
               'diff': f[seat]['money'] - f[1 - seat]['money']}
        return cand, opp, seed, seat, f[seat]['money'], f[1 - seat]['money'], met
    except Exception as e:
        return cand, opp, seed, seat, 0.0, 0.0, None


def run(pool, cands, opps, seeds, metrics=False):
    jobs = [(c, o, s, seat, metrics) for c in cands for o in opps for s in seeds for seat in (0, 1)]
    res = pool.map(job, jobs, chunksize=2)
    agg = {}
    for c, o, s, seat, me, op, met in res:
        a = agg.setdefault(c, {'w': collections.Counter(), 'n': collections.Counter(), 'met': collections.Counter(), 'mn': 0})
        a['w'][o] += 1 if me > op else 0; a['n'][o] += 1
        if met:
            for k, v in met.items(): a['met'][k] += v
            a['mn'] += 1
    out = {}
    for c, a in agg.items():
        per = {o: 100.0 * a['w'][o] / max(1, a['n'][o]) for o in opps}
        m = {k: v / max(1, a['mn']) for k, v in a['met'].items()}
        out[c] = {'per': per, 'min': min(per.values()), 'mean': sum(per.values()) / len(per), 'met': m}
    return out


def perturb(table, struct, block, rng, scale):
    t = {d: list(v) for d, v in table.items()}
    lo_d, hi_d = block
    for d in range(lo_d, hi_d + 1):
        for i, k in enumerate(KEYS):
            if rng.random() < 0.5:
                lo, hi = BOUND[k]
                sig = max(1.0, (hi - lo) * 0.08) * scale
                t[d][i] = int(min(hi, max(lo, t[d][i] + round(rng.gauss(0, sig)))))
    if MONO:
        for d in range(1, 30):
            for i in (0, 1, 2, 3):
                if d < 29: t[d][i] = max(t[d][i], t[d - 1][i])
    st = dict(struct)
    for k, (lo, hi, sig) in STRUCT.items():
        if rng.random() < 0.4:
            v = st.get(k, lo) + rng.gauss(0, sig * scale)
            st[k] = int(round(min(hi, max(lo, v)))) if isinstance(BOUND.get(k, (0, 0))[0], int) and k in ('build_days', 'fert_res') else round(min(hi, max(lo, v)), 3)
    return {d: tuple(v) for d, v in t.items()}, st


def main():
    tag = sys.argv[1]; arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    rounds, pop, nseeds = int(arg('--rounds', 5)), int(arg('--pop', 10)), int(arg('--seeds', 8))
    base = arg('--base', 'vN15a.py')
    screen_seeds = [1510000 + 10000 * i for i in range(nseeds)]
    ruler_seeds = [1510000 + 10000 * i for i in range(16)]
    rng = random.Random(20260905)
    table = interp(ANCHOR)
    struct = dict(DEFAULT_STRUCT)
    blocks = [(0, 5), (6, 11), (12, 17), (18, 23), (24, 29)]
    hold_seeds = [2510000 + 10000 * i for i in range(12)]   # 漏洞2: 留出块中检
    log = []; SPEAR = []; no_accept = 0; best_tbl = None; best_str = None
    with mp.Pool(int(os.environ.get('SS_PROCS', '8'))) as pool:   # 漏洞10: 默认 8, 给每日底座巡检留 4
        r0 = run(pool, [base], RULER_OPPS, ruler_seeds)
        g0 = run(pool, [base], GUARD_OPPS, ruler_seeds[:8])
        best_min, best_mean = r0[base]['min'], r0[base]['mean']
        print('基线 %s 同档位: mean %.1f%% min %.1f%% %s' % (base, best_mean, best_min, {k[:5]: round(v) for k, v in r0[base]['per'].items()}), flush=True)
        print('基线 %s 公开家族(地板): %s' % (base, {k[:4]: round(v) for k, v in g0[base]['per'].items()}), flush=True)
        _b = run(pool, [base], SCREEN_OPPS, screen_seeds, metrics=True)
        base_rev = _b[base]['met']['rev']
        print('基线自身结算收入(粗筛口径): %.0f | 覆盖率 %.2f' % (base_rev, _b[base]['met']['cover']), flush=True)
        for rd in range(rounds):
            blk = blocks[rd % len(blocks)]
            cands = []
            for i in range(pop):
                t2, s2 = perturb(table, struct, blk, rng, 1.0 - 0.12 * rd)
                cands.append((materialize('%s_r%d_%02d' % (tag, rd, i), base, t2, s2), t2, s2))
            sc = run(pool, [c[0] for c in cands], SCREEN_OPPS, screen_seeds, metrics=True)
            # 粗筛序: 双侧钱差为主(避免「只顾自家产量」的局部最优), 覆盖率为辅, 件数只作平局打破
            # 主目标 = 自身经济绝对量(结算收入 + 覆盖率), 双侧钱差只作辅项(权重 0.3):
            # 对手池是「验尺子」不是「优化对象」——以钱差为主会把策略特化成压制这几个对手(USER 0905)
            def _score(c):
                m = sc[c[0]]['met']
                return m['rev'] + 4000 * m['cover'] + 0.3 * m['diff']
            ranked = sorted(cands, key=lambda c: -_score(c))
            _vals = [_score(c) for c in cands]
            _sd = (sum((v - sum(_vals) / len(_vals)) ** 2 for v in _vals) / max(1, len(_vals) - 1)) ** 0.5
            _gap = _score(ranked[2]) - _score(ranked[3]) if len(ranked) > 3 else 1e9
            _informative = _gap >= _sd / max(1.0, len(_vals) ** 0.5)
            if not _informative: print('   粗筛无信息(前3与第4差 %.0f < SE %.0f), 本轮不采纳' % (_gap, _sd / max(1.0, len(_vals) ** 0.5)), flush=True)
            top3 = ranked[:3]
            proxy_rank = {c[0]: i for i, c in enumerate(ranked)}
            rr = run(pool, [c[0] for c in top3], RULER_OPPS, ruler_seeds)
            gg = run(pool, [c[0] for c in top3], GUARD_OPPS, ruler_seeds[:8])
            win = max(top3, key=lambda c: (rr[c[0]]['mean'], rr[c[0]]['min']))
            m = rr[win[0]]; mg = gg[win[0]]
            line = 'round %d 块 d%d-%d: 同档位 mean %.1f%% min %.1f%% %s | 代理(麦/奶/莓/覆盖) %.0f/%.0f/%.0f/%.2f' % (
                rd, blk[0], blk[1], m['mean'], m['min'], {k[:5]: round(v) for k, v in m['per'].items()},
                sc[win[0]]['met']['wheat'], sc[win[0]]['met']['milk'], sc[win[0]]['met']['straw'], sc[win[0]]['met']['cover'])
            print(line, flush=True); log.append(line)
            _floor_ok = all(mg['per'][o] >= g0[base]['per'][o] - 8.0 for o in GUARD_OPPS)
            if not _floor_ok:
                print('   驳回: 公开家族塌陷 >8pp %s' % {k[:4]: round(mg['per'][k] - g0[base]['per'][k]) for k in GUARD_OPPS}, flush=True)
            try:
                _rr = sorted(top3, key=lambda c: -(rr[c[0]]['mean'])); _rk = {c[0]: i for i, c in enumerate(_rr)}
                SPEAR.append(([proxy_rank[c[0]] for c in top3], [_rk[c[0]] for c in top3]))
            except Exception: pass
            _rev_ok = sc[win[0]]['met']['rev'] >= base_rev * 0.98
            if not _rev_ok: print('   驳回: 自身结算收入 %.0f < 基线 %.0f 的 98%%(疑似靠压制对手取胜)' % (sc[win[0]]['met']['rev'], base_rev), flush=True)
            if _informative and _floor_ok and _rev_ok and (m['mean'], m['min']) > (best_mean, best_min):
                # 漏洞4: 留一验证 —— 本轮变动的每个结构旋钮单独退回默认, 若退回后不变差则判为无贡献, 永久退回
                _changed = [k for k in STRUCT if abs(win[2].get(k, 0) - struct.get(k, 0)) > 1e-9]
                _kept = dict(win[2])
                for k in _changed:
                    _try = dict(_kept); _try[k] = struct.get(k, DEFAULT_STRUCT[k])
                    _c = materialize('%s_r%d_loo_%s' % (tag, rd, k), base, win[1], _try)
                    _r = run(pool, [_c], RULER_OPPS, ruler_seeds[:8])
                    if _r[_c]['mean'] >= m['mean'] - 0.5:
                        _kept = _try; print('   留一: %s 无贡献, 退回 %s' % (k, _try[k]), flush=True)
                best_min, best_mean = m['min'], m['mean']; table, struct = win[1], _kept; best_tbl, best_str = win[1], _kept
                json.dump({'table': {d: list(v) for d, v in table.items()}, 'struct': struct, 'min': best_min, 'mean': best_mean},
                          open(os.path.join(OUT, 'struct_%s.json' % tag), 'w'))
                print('   采纳(历史最好 mean %.1f%% min %.1f%%)' % (best_mean, best_min), flush=True)
                no_accept = 0
            else:
                no_accept += 1
            if (rd + 1) % 4 == 0 and best_tbl is not None:
                _h = materialize(tag + '_mid', base, table, struct)
                _hs = run(pool, [base, _h], RULER_OPPS, hold_seeds)
                _ok = _hs[_h]['mean'] >= _hs[base]['mean']
                print('   留出块中检: 基线 %.1f%% 当前 %.1f%% -> %s' % (_hs[base]['mean'], _hs[_h]['mean'], '保留' if _ok else '回滚'), flush=True)
                if not _ok: table, struct = best_tbl, best_str
            if no_accept >= 3:
                print('   连续 %d 轮未采纳: 缩小扰动' % no_accept, flush=True)
            if no_accept >= 6:
                print('   连续 6 轮未采纳, 提前停止', flush=True); break
        materialize(tag + '_best', base, table, struct)
    open(os.path.join(OUT, 'struct_%s.log' % tag), 'w').write('\n'.join(log))
    print('最优 -> dev/_%s_best.py' % tag)


if __name__ == '__main__':
    main()
