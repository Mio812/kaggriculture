# 参数人口搜索(CEM): 对 vN10p 的 _V(17 估值) + _P(6 个 L1 旋钮) 做交叉熵法搜索
# 评估 = 大竞技场同尺(家族去重权重, 配对钱差 = 我方钱 − 对手钱, 双席), kagsim 逐位精确
# 并行 = 按「局」分作业铺满全部逻辑核(每代 25 候选 × 80 局 = 2000 局, 无尾巴); 状态持久化, 可分段续跑(后台 Bash 10 分钟上限)
# 用法: python param_search.py [gens_this_run=3] [pop=24] [elite=6] [tag=cem_0902]
#   状态文件 /mnt/d/kaggle/data/search/<tag>_state.json 存在即续跑; 每代记录 <tag>.jsonl; 最优参数 <tag>_best.json
# 训练块轮换 1400000/1400037, 验证块 1400074/1400111(仅在 --validate 时跑)
import os, sys, json, math, time, random
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
import kagsim

DEV = GA.DEV
CAND = os.path.join(DEV, os.environ.get('SEARCH_CAND', 'vN11p.py'))   # 0902 晚起搜 vN11p(含普查派生的 L1 旋钮); 可用环境变量切换
ROSTER = [(fn, tier, w) for fn, tier, w in GA.ROSTER if w > 0 and tier != 'T0' and os.path.exists(os.path.join(DEV, fn))]
VERDICT = [1500000, 1600000, 1700000]   # 官方判决块(与训练/验证块永久分离)
PER = 3   # 每块 3 个种子(反应式池变小后用更多种子压噪声)
OWN_TOL = 2000.0   # 我方均钱低于现任超过此数即罚(防「牺牲产量换压制」)
BLOCKS = [1400000, 1400037, 1400074, 1400111]
OUTDIR = '/mnt/d/kaggle/data/search'

def base_dims():
    m = GA.load_agent(CAND, 'base')
    dims = []
    for k, v in m._V.items():
        dims.append(('V.' + k, 'V', 'int' if isinstance(v, int) else 'float', float(v)))
    for k, v in m._P.items():
        dims.append(('P.' + k, 'P', 'int' if isinstance(v, int) else 'float', float(v)))
    return dims

def decode(dims, z):
    V, P = {}, {}
    for (name, grp, typ, v0), zi in zip(dims, z):
        val = math.exp(zi)
        if typ == 'int': val = int(round(val))
        (V if grp == 'V' else P)[name.split('.', 1)[1]] = val
    P['straw_cap'] = int(max(0, min(60, P.get('straw_cap', 40))))
    P['melon_cap'] = int(max(0, min(30, P.get('melon_cap', 6))))
    P['hands_late'] = int(max(4, min(14, P.get('hands_late', 12))))
    P['melon_day_end'] = int(max(6, min(16, P.get('melon_day_end', 6))))
    P['fert_res'] = int(max(0, min(20, P.get('fert_res', 4))))
    # 普查派生的 L1 旋钮边界(vN11p; 范围 = 前 6 家族普查分布的包络, 见 census_summary.md)
    def _ci(k, lo, hi, d):
        if k in P: P[k] = int(max(lo, min(hi, P[k])))
        else: P[k] = d
    _ci('d0_cows', 0, 4, 2); _ci('d0_sheep', 0, 5, 3); _ci('d0_melons', 0, 20, 0); _ci('d0_wheat', 0, 20, 10); _ci('d0_straw', 0, 6, 3)
    # d0 现金约束: 3000 − 雇工 ≥ 买单总价, 超出时先削瓜再削麦
    while 400 * P['d0_cows'] + 500 * P['d0_sheep'] + 80 * P['d0_melons'] + 10 * P['d0_wheat'] + 100 * P['d0_straw'] > 2900:
        if P['d0_melons'] > 0: P['d0_melons'] -= 1
        elif P['d0_straw'] > 0: P['d0_straw'] -= 1
        elif P['d0_wheat'] > 0: P['d0_wheat'] -= 1
        elif P['d0_sheep'] > 0: P['d0_sheep'] -= 1
        else: P['d0_cows'] = max(0, P['d0_cows'] - 1); break
    _ci('hands_early', 2, 8, 6); _ci('hands_mid', 4, 12, 8); _ci('hands_mid_day', 3, 9, 4)
    _ci('melon_wave2', 0, 12, 0); _ci('melon_wave2_day', 5, 12, 7)
    _ci('straw_start', 3, 8, 4); _ci('straw_wave', 5, 12, 7); P['straw_wave'] = max(P['straw_wave'], P['straw_start'])
    _ci('cap_cow', 0, 10, 0); _ci('cap_sheep', 0, 10, 0); _ci('cap_goose', 0, 10, 0)
    _ci('land_day1', 4, 9, 7); _ci('land_day2', 6, 14, 9); P['land_day2'] = max(P['land_day2'], P['land_day1'] + 1)
    _ci('wheat_cap', 0, 40, 14)
    if 'vol_k' in P: P['vol_k'] = max(1.0, min(6.0, P['vol_k']))
    # SEARCH_SPACE.md 第五节的 22 个旋钮边界
    _ci('wheat_cut_early', 2, 4, 3); _ci('wheat_cut_late', 3, 5, 4); P['wheat_cut_late'] = max(P['wheat_cut_late'], P['wheat_cut_early'])
    _ci('herd_end_day', 8, 24, 16); _ci('straw_daily', 1, 40, 40); _ci('hands_late_k', 3, 9, 5)
    _ci('endgame_day', 20, 28, 24); _ci('reserve_days', 0, 30, 30)
    def _cf(k, lo, hi, d):
        if k in P: P[k] = float(max(lo, min(hi, P[k])))
        else: P[k] = d
    _cf('herd_ratio_min', 0.2, 1.0, 0.7); _cf('herd_slope_min', -0.6, 0.0, -0.25)
    _cf('press_half', 0.3, 0.8, 0.6); _cf('press_zero', 0.6, 0.98, 0.85); P['press_zero'] = max(P['press_zero'], P['press_half'] + 0.05)
    _cf('sell_cap_k', 0.1, 1.0, 0.5); _cf('feed_buf_k', 0.5, 2.0, 1.0)
    for k in ('floor_milk', 'floor_wool', 'floor_straw', 'floor_egg', 'floor_melon', 'floor_fert'): _cf(k, 0.1, 2.5, 1.0)
    _cf('plant_labor_k', 1.5, 6.0, 3.3); _cf('late_k', 1.0, 4.0, 2.0); _cf('water_dying_k', 1.0, 12.0, 6.0)
    _cf('harv_full_k', 0.3, 1.2, 0.9); _cf('harv_part_k', 0.1, 1.0, 0.5)
    V['wheat_k'] = int(max(1, min(8, V.get('wheat_k', 4))))
    V['fert_take'] = int(max(1, min(12, V.get('fert_take', 8))))
    return V, P

def play_job(job):
    # opp_fn: 文件名(固定池) 或 ('self', V2, P2)(我方一侧: 现任/上代最优/精英存档 —— 双向博弈, USER 0902)
    ci, V, P, opp_fn, seed, seat, w = job
    try:
        a = GA.load_agent(CAND, 'c'); a._V.update(V); a._P.update(P)
        if isinstance(opp_fn, tuple):
            b = GA.load_agent(CAND, 'o'); b._V.update(opp_fn[1]); b._P.update(opp_fn[2])
        else:
            b = GA.load_agent(os.path.join(DEV, opp_fn), 'o')
        g = kagsim.Game(seed)
        for _ in range(720):
            if seat == 0: g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
            else: g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
        me = g.observe(seat)['farms'][seat]['money']
        op = g.observe(1 - seat)['farms'][1 - seat]['money']
        return ci, w, me, op, None
    except Exception as e:
        return ci, w, 0.0, 0.0, '%s: %s' % (opp_fn, str(e)[:80])

def eval_population(pool, cands, seed0, self_opps=()):
    # self_opps: [((V2, P2), weight), ...] 我方一侧的对手(双向博弈): 候选要同时打赢固定池和「学到同样东西的自己」
    jobs = []
    for ci, (V, P) in enumerate(cands):
        for fn, tier, w in ROSTER:
            for i in range(PER):
                for seat in (0, 1):
                    jobs.append((ci, V, P, fn, seed0 + i * 37, seat, w))
        for (V2, P2), w in self_opps:
            for i in range(PER):
                for seat in (0, 1):
                    jobs.append((ci, V, P, ('self', V2, P2), seed0 + i * 37, seat, w))
    agg = [{'w': 0.0, 'd': 0.0, 'me': 0.0, 'op': 0.0, 'n': 0, 'err': None} for _ in cands]
    for ci, w, me, op, err in pool.imap_unordered(play_job, jobs, chunksize=4):
        a = agg[ci]
        if err: a['err'] = err; continue
        a['w'] += w; a['d'] += w * (me - op); a['me'] += w * me; a['op'] += w * op; a['n'] += 1
    out = []
    for a in agg:
        if a['err'] or a['w'] <= 0: out.append({'score': -1e9, 'me': 0, 'op': 0, 'err': a['err']})
        else: out.append({'score': a['d'] / a['w'], 'me': a['me'] / a['w'], 'op': a['op'] / a['w'], 'n': a['n']})
    return out

def main():
    gens = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    pop = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    elite = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    tag = sys.argv[4] if len(sys.argv) > 4 else 'cem_0902'
    validate = '--validate' in sys.argv
    os.makedirs(OUTDIR, exist_ok=True)
    state_f = os.path.join(OUTDIR, tag + '_state.json'); log_f = os.path.join(OUTDIR, tag + '.jsonl')
    dims = base_dims()
    inc_z = [math.log(max(1e-3, d[3])) for d in dims]
    two_sided = '--one-sided' not in sys.argv
    # 分组搜索(SEARCH_SPACE.md 四): --group=L1|L2|L0|all —— 只扰动该组维度, 其余固定在初始均值(先验/现任)
    L1_KEYS = {'d0_cows', 'd0_sheep', 'd0_melons', 'd0_wheat', 'd0_straw', 'melon_wave2_day', 'melon_wave2', 'melon_day_end', 'melon_cap',
               'straw_start', 'straw_wave', 'straw_cap', 'straw_daily', 'wheat_cap', 'wheat_cut_early', 'wheat_cut_late', 'cap_cow', 'cap_sheep', 'cap_goose',
               'herd_scale', 'herd_end_day', 'herd_ratio_min', 'herd_slope_min', 'vol_k', 'land_day1', 'land_day2', 'hands_early', 'hands_mid', 'hands_mid_day', 'hands_late', 'hands_late_k'}
    L2_KEYS = {'floor_scale', 'floor_milk', 'floor_wool', 'floor_straw', 'floor_egg', 'floor_melon', 'floor_fert', 'press_half', 'press_zero', 'endgame_day', 'sell_cap_k', 'fert_res', 'feed_buf_k'}
    group = next((a[8:] for a in sys.argv if a.startswith('--group=')), 'all')
    def in_group(name):
        grp, k = name.split('.', 1)
        if group == 'all': return True
        if group == 'L1': return grp == 'P' and k in L1_KEYS
        if group == 'L2': return grp == 'P' and k in L2_KEYS
        if group == 'L0': return grp == 'V' or (grp == 'P' and k not in L1_KEYS and k not in L2_KEYS)
        return True
    active = [in_group(d[0]) for d in dims]
    print('搜索组 %s: 活跃维度 %d / %d' % (group, sum(active), len(dims)), flush=True)
    bank, prev_best, last_top = [], None, []
    if os.path.exists(state_f):
        st = json.load(open(state_f)); mu, sd, gen0, best = st['mu'], st['sd'], st['gen'], st['best']
        bank = st.get('bank', []); prev_best = st.get('prev_best'); last_top = st.get('last_top', [])
        if '--reset-best' in sys.argv: best = None; print('重置最优记录(目标函数切换为双向)', flush=True)
        print('续跑: 从 gen%d 开始, 已有最优增量 %s, 存档 %d' % (gen0, best[0] if best else None, len(bank)), flush=True)
    else:
        mu, sd, gen0, best = list(inc_z), [0.35] * len(dims), 0, None
        # 先验初始化(--init=path.json, 形如 {"P": {...}, "V": {...}}): 用普查中位(F1-set)当 CEM 初始均值, 43 维随机起点全是坏解(冒烟 pop 均值 −52k)
        for a in sys.argv:
            if a.startswith('--init='):
                pri = json.load(open(a[7:]))
                for j, (name, grp, typ, v0) in enumerate(dims):
                    src = pri.get(grp, {})
                    k = name.split('.', 1)[1]
                    if k in src and float(src[k]) > 0: mu[j] = math.log(float(src[k]))
                print('先验初始化自', a[7:], flush=True)
    rng = random.Random(902 + gen0)
    nproc = mp.cpu_count()
    inc = decode(dims, inc_z)
    def self_pool():
        # 双向博弈的对手池(USER 0902「这是双方博弈」): 现任冠军 3.0 + 上代最优 2.0 + 最近 3 代精英存档各 1.0
        if not two_sided: return []
        sp = [((inc[0], inc[1]), 3.0)]
        if prev_best: sp.append(((prev_best[0], prev_best[1]), 2.0))
        sp += [((b[0], b[1]), 1.0) for b in bank[-3:]]
        return sp
    print('dims=%d pop=%d elite=%d gens=%d procs=%d roster=%d self_opps=%d two_sided=%s' % (
        len(dims), pop, elite, gens, nproc, len(ROSTER), len(self_pool()), two_sided), flush=True)
    with mp.Pool(nproc) as pool:
        for gen in range(gen0, gen0 + gens):
            seed0 = BLOCKS[gen % 2]
            zs = [[(rng.gauss(m, s) if act else m) for m, s, act in zip(mu, sd, active)] for _ in range(pop)]
            cands = [decode(dims, z) for z in zs] + [decode(dims, inc_z)]
            sp = self_pool()
            t0 = time.time()
            res = eval_population(pool, cands, seed0, sp)
            inc_score = res[-1]['score']; inc_own = res[-1]['me']; res = res[:-1]
            for r in res:
                if r['score'] > -1e8: r['raw'] = r['score']; r['score'] = r['score'] - max(0.0, inc_own - r['me'] - OWN_TOL)
            order = sorted(range(pop), key=lambda i: -res[i]['score'])
            el = order[:elite]
            for i in el:
                d = res[i]['score'] - inc_score
                if best is None or d > best[0]:
                    best = [d, cands[i][0], cands[i][1], gen, res[i]['score'], inc_score]
            prev_best = [cands[order[0]][0], cands[order[0]][1]]
            bank = (bank + [prev_best])[-3:]
            last_top = [[cands[i][0], cands[i][1]] for i in order[:3]]
            for j in range(len(dims)):
                if not active[j]: continue   # 非活跃组维度不更新(分组搜索)
                em = sum(zs[i][j] for i in el) / elite
                es = math.sqrt(sum((zs[i][j] - em) ** 2 for i in el) / elite)
                mu[j] = 0.3 * mu[j] + 0.7 * em
                sd[j] = max(0.05, 0.3 * sd[j] + 0.7 * es)
            top = res[order[0]]
            line = {'gen': gen, 'block': seed0, 'incumbent': round(inc_score), 'best': round(top['score']), 'best_delta': round(top['score'] - inc_score),
                    'elite_mean': round(sum(res[i]['score'] for i in el) / elite), 'pop_mean': round(sum(r['score'] for r in res if r['score'] > -1e8) / max(1, sum(1 for r in res if r['score'] > -1e8))),
                    'best_me': round(top.get('me', 0)), 'best_op': round(top.get('op', 0)), 'sec': round(time.time() - t0),
                    'best_V': cands[order[0]][0], 'best_P': cands[order[0]][1], 'errors': [r.get('err') for r in res if r.get('err')][:3]}
            print(json.dumps(line, ensure_ascii=False), flush=True)
            with open(log_f, 'a') as f: f.write(json.dumps(line, ensure_ascii=False) + '\n')
            json.dump({'mu': mu, 'sd': sd, 'gen': gen + 1, 'best': best, 'bank': bank, 'prev_best': prev_best, 'last_top': last_top}, open(state_f, 'w'))
        if validate and best:
            # 赢家诅咒对策: 记录的最优 + 末代前 3, 在两个训练块上重评(含我方一侧), 取「两块增量的最小值」最大者
            finalists = [[best[1], best[2]]] + [t for t in last_top if t != [best[1], best[2]]]
            sp = self_pool()
            mins = []
            for fi, (Vf, Pf) in enumerate(finalists):
                ds = []
                for b in BLOCKS[:2]:
                    r = eval_population(pool, [(Vf, Pf), inc], b, sp)
                    ds.append(r[0]['score'] - r[1]['score'] - max(0.0, r[1]['me'] - r[0]['me'] - OWN_TOL))
                mins.append(min(ds)); print('  决赛 %d: 两训练块增量 %s → min %+.0f' % (fi, [round(x) for x in ds], min(ds)), flush=True)
            fb = max(range(len(finalists)), key=lambda i: mins[i])
            best = [mins[fb], finalists[fb][0], finalists[fb][1], best[3], 0, 0]
            d, V, P, gen, sc, incs = best
            print('== 验证(留出块 %s, 含我方一侧对手 %d): 候选来自 gen%d, 训练块增量 %+.0f ==' % (BLOCKS[2:], len(self_pool()), gen, d), flush=True)
            rows = []
            for b in BLOCKS[2:]:
                sp = self_pool()
                r = eval_population(pool, [(V, P), inc], b, sp)
                # 镜像水平(候选 vs 自己 / 现任 vs 自己): 同策略碰撞的深浅
                mr = eval_population(pool, [(V, P)], b, [((V, P), 1.0)])[0] if False else None
                rows.append((b, r[0]['score'], r[1]['score']))
                print('  block %d: 候选 %+.0f (我 %.0f/对 %.0f)  现任 %+.0f (我 %.0f/对 %.0f)  增量 %+.0f' % (
                    b, r[0]['score'], r[0]['me'], r[0]['op'], r[1]['score'], r[1]['me'], r[1]['op'], r[0]['score'] - r[1]['score']), flush=True)
            # 镜像: 候选×候选 与 现任×现任 的均钱(kagsim 直跑)
            for name, (VV, PP) in (('候选', (V, P)), ('现任', inc)):
                ms = []
                for b in BLOCKS[2:]:
                    for i in range(2):
                        a = GA.load_agent(CAND, 'm1'); a._V.update(VV); a._P.update(PP)
                        c = GA.load_agent(CAND, 'm2'); c._V.update(VV); c._P.update(PP)
                        g = kagsim.Game(b + i * 37)
                        for _ in range(720): g.step(a.agent(g.observe(0)), c.agent(g.observe(1)))
                        ms += [g.observe(0)['farms'][0]['money'], g.observe(1)['farms'][1]['money']]
                print('  镜像 %s: 均钱 %.0f  (%s)' % (name, sum(ms) / len(ms), ' '.join('%.0f' % x for x in ms)), flush=True)
            json.dump({'V': V, 'P': P, 'gen': gen, 'train_delta': d, 'valid': rows}, open(os.path.join(OUTDIR, tag + '_best.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
