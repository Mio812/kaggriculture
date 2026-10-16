# 动态策略训练(0903, USER:「PTCG 是静态模拟的问题, 现在应该怎么做好动态策略的训练」):
#   对手池 = 四组 {强磁带, 天梯输局带, 反应式公开 bot(v48/rayk), 自家池(镜像 + 历代精英)};
#   目标 = min 组均钱(分组最小值, 防单方面特化) 在固定店配对种子上; 每代把精英加入自家池(最佳响应迭代 / PSRO-lite);
#   搜索 = CEM(对数空间), 旋钮子集可选. 不提交.
# 用法: python dyn_search.py TAG [--gens 6] [--pop 16] [--elite 4] [--seeds 8] [--base prior_vN12n.json] [--keys k1,k2,...] [--resume]
import os, sys, json, math, random, time, re, statistics
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
DEV = GA.DEV; OUT = '/mnt/d/kaggle/data/search'
GROUPS = {
    'tape': ['vT_kenjo158.py', 'vPK_iulian_s2821_99k.py'],
    'ladder': ['oppLAD_55963377_104876680_s1093_95k.py', 'oppLAD_55963377_104877480_s1044_115k.py', 'oppLAD_55963377_104881812_s1045_84k.py'],
    'react': ['v48_agent.py', 'pub_rayk_c92.py'],
}
DEFAULT_KEYS = ['d0_cows', 'd0_sheep', 'd0_melons', 'd0_wheat', 'd0_straw', 'plant_last_straw', 'plant_last_melon', 'plant_last_wheat', 'wheat_buy_last', 'hands_min_early', 'hands_min_late', 'reserve_base', 'buy_px_mult', 'bo_land', 'bo_herd', 'bo_straw', 'bo_melon', 'bo_wheat', 'wheat_bulk_days', 'wheat_bulk_px', 'hands_late_from', 'hands_late2', 'land_day3', 'straw_end_day', 'melon_harvest_age', 'cows_first', 'rich_cash', 'fert_res', 'drop_full_n', 'drop_eve_h', 'water_idle_k', 'wheat_water_k', 'wheat_fert_from', 'fert_buy_px', 'cap_cow', 'cap_sheep', 'straw_cap', 'wheat_cap', 'melon_cap', 'melon_wave2', 'melon_wave2_day', 'hands_early', 'hands_mid', 'hands_late', 'hands_mid_day', 'straw_start', 'straw_full_day',
                'feed_buf_k', 'land_day1', 'land_day2', 'herd_scale', 'herd_shop_base', 'herd_shop_base_sheep', 'herd_shop_k', 'herd_slack', 'goose_base', 'fert_buy_px', 'wheat_yu_cut',
                'V.water', 'V.feed', 'V.care_k', 'V.fert_k', 'V.plant_straw', 'V.plant_wheat', 'V.walk', 'V.stick', 'V.drop_k']
INT_KEYS = {'d0_cows', 'd0_sheep', 'd0_melons', 'd0_wheat', 'd0_straw', 'plant_last_straw', 'plant_last_melon', 'plant_last_wheat', 'wheat_buy_last', 'hands_min_early', 'hands_min_late', 'reserve_base', 'wheat_bulk_days', 'hands_late_from', 'hands_late2', 'land_day3', 'straw_end_day', 'melon_harvest_age', 'cows_first', 'rich_cash', 'fert_res', 'drop_full_n', 'drop_eve_h', 'wheat_fert_from', 'cap_cow', 'cap_sheep', 'straw_cap', 'wheat_cap', 'melon_cap', 'melon_wave2', 'melon_wave2_day', 'hands_early', 'hands_mid', 'hands_late', 'hands_mid_day', 'straw_start', 'straw_full_day', 'land_day1', 'land_day2', 'herd_shop_base', 'herd_shop_base_sheep', 'goose_base', 'wheat_yu_cut'}
BOUNDS = {'d0_cows': (0, 4), 'd0_sheep': (0, 4), 'd0_melons': (0, 16), 'd0_wheat': (0, 14), 'd0_straw': (0, 12), 'plant_last_straw': (10, 22), 'plant_last_melon': (12, 20), 'plant_last_wheat': (20, 27), 'wheat_buy_last': (20, 27), 'hands_min_early': (2, 6), 'hands_min_late': (3, 8), 'reserve_base': (5, 120), 'buy_px_mult': (1.0, 1.4), 'bo_land': (0.5, 7.0), 'bo_herd': (0.5, 7.0), 'bo_straw': (0.5, 7.0), 'bo_melon': (0.5, 7.0), 'bo_wheat': (0.5, 7.0), 'wheat_bulk_days': (0, 5), 'wheat_bulk_px': (15, 60), 'hands_late_from': (10, 30), 'hands_late2': (6, 13), 'land_day3': (10, 40), 'straw_end_day': (12, 26), 'melon_harvest_age': (10, 12), 'cows_first': (2, 8), 'rich_cash': (1000, 12000), 'fert_res': (0, 8), 'drop_full_n': (4, 24), 'drop_eve_h': (14, 22), 'water_idle_k': (0.02, 0.5), 'wheat_water_k': (0.5, 3.0), 'wheat_fert_from': (0, 20), 'fert_buy_px': (15, 90), 'cap_cow': (2, 12), 'cap_sheep': (1, 8), 'straw_cap': (16, 44), 'wheat_cap': (10, 60), 'melon_cap': (6, 20), 'melon_wave2': (0, 14), 'melon_wave2_day': (5, 13), 'hands_early': (3, 8), 'hands_mid': (6, 12), 'hands_late': (8, 13),
          'hands_mid_day': (3, 9), 'straw_start': (3, 8), 'straw_full_day': (8, 16), 'feed_buf_k': (0.5, 3.0), 'land_day1': (4, 12), 'land_day2': (8, 18), 'herd_scale': (0.7, 1.3), 'herd_shop_base': (2, 8), 'herd_shop_base_sheep': (1, 5),
          'herd_shop_k': (0.5, 4.0), 'herd_slack': (1.0, 3.0), 'goose_base': (0, 4), 'fert_buy_px': (20, 90), 'wheat_yu_cut': (2, 4), 'V.water': (15, 120), 'V.feed': (60, 400), 'V.care_k': (0.3, 2.0), 'V.fert_k': (0.3, 1.5), 'V.plant_straw': (100, 700),
          'V.plant_wheat': (40, 400), 'V.walk': (8, 50), 'V.stick': (5, 80), 'V.drop_k': (0.05, 0.5)}
def materialize(name, base_prior, P_over, V_over):
    pri = json.load(open(os.path.join('/mnt/d/kaggle/data/census', base_prior)))
    src = open(os.path.join(DEV, 'vN12a.py'), encoding='utf-8').read()
    m = re.search(r'^_P = (\{.*\})$', src, flags=re.M); P = eval(m.group(1)); P.update(pri['P']); P.update(P_over)
    if any(k.startswith('bo_') for k in P_over): P['bo_mode'] = 1
    cost = 400 * P['d0_cows'] + 500 * P['d0_sheep'] + 80 * P['d0_melons'] + 10 * P['d0_wheat'] + 100 * P['d0_straw']
    while cost > 2900 and (P['d0_straw'] > 0 or P['d0_melons'] > 0 or P['d0_sheep'] > 0 or P['d0_cows'] > 0):
        for kk, cc in (('d0_straw', 100), ('d0_melons', 80), ('d0_sheep', 500), ('d0_cows', 400)):
            if cost > 2900 and P[kk] > 0: P[kk] -= 1; cost -= cc
    V = dict(pri['V']); V.update(V_over)
    src = src.replace(m.group(0), '_P = ' + repr(P))
    m2 = re.search(r'^_V = (\{.*\})$', src, flags=re.M); src = src.replace(m2.group(0), '_V = ' + repr(V))
    open(os.path.join(DEV, name + '.py'), 'w', encoding='utf-8').write('# dyn_search candidate\n' + src)
    return P, V
def job(a):
    cand, opp, seed, seat = a
    try:
        import kagsim; kagsim.set_fixed_shops(True)
        me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, opp), seed, seat)
        return cand, opp, seed, seat, me, op, None
    except Exception as e:
        return cand, opp, seed, seat, 0.0, 0.0, str(e)[:60]
def evaluate(pool, cands, seeds, groups):
    jobs = [(c, o, s, seat) for c in cands for g in groups.values() for o in g for s in seeds for seat in (0, 1)]
    res = pool.map(job, jobs, chunksize=2)
    R = {}; W = {}; D = {}
    for c, o, s, seat, me, op, err in res:
        if err: print('ERR', c, o, err)
        R.setdefault(c, {}).setdefault(o, []).append(me); W.setdefault(c, {}).setdefault(o, []).append(1.0 if me > op else 0.0); D.setdefault(c, {}).setdefault(o, []).append(me - op)
    out = {}
    for c in cands:
        gm = {}
        for gname, opps in groups.items():
            src = W if os.environ.get('DYN_METRIC') == 'win' else (D if os.environ.get('DYN_METRIC') == 'diff' else R)
            vals = [x for o in opps for x in src.get(c, {}).get(o, [])]
            gm[gname] = (sum(vals) / len(vals) if vals else 0.0) * (100.0 if os.environ.get('DYN_METRIC') == 'win' else 1.0)
        out[c] = {'groups': gm, 'score': min(gm.values()) if gm else 0.0, 'mean': sum(gm.values()) / max(1, len(gm))}
    return out
def main():
    tag = sys.argv[1]
    arg = lambda k, d: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    gens, pop, elite, nseeds = int(arg('--gens', 6)), int(arg('--pop', 16)), int(arg('--elite', 4)), int(arg('--seeds', 8))
    base_prior = arg('--base', 'prior_vN12n.json'); keys = arg('--keys', ','.join(DEFAULT_KEYS)).split(',')
    os.makedirs(OUT, exist_ok=True); state_f = os.path.join(OUT, tag + '_state.json'); log_f = os.path.join(OUT, tag + '.jsonl')
    pri = json.load(open(os.path.join('/mnt/d/kaggle/data/census', base_prior)))
    def cur(k): return float(pri['V'][k[2:]]) if k.startswith('V.') else float(pri['P'][k])
    if '--resume' in sys.argv and os.path.exists(state_f):
        st = json.load(open(state_f)); mu, sd, gen0, self_pool = st['mu'], st['sd'], st['gen'], st['self_pool']
    else:
        mu = {k: math.log(max(1e-3, cur(k))) for k in keys}; sd = {k: float(os.environ.get('DYN_SD', '0.25')) for k in keys}; gen0 = 0; self_pool = []
    rng = random.Random(1234 + gen0)
    groups = dict(json.loads(os.environ['DYN_GROUPS'])) if os.environ.get('DYN_GROUPS') else dict(GROUPS); _selfbase = os.environ.get('DYN_SELF', 'vN12n.py'); groups['self'] = [_selfbase] + self_pool[-2:]
    with mp.Pool(mp.cpu_count()) as pool:
        for gen in range(gen0, gen0 + gens):
            t0 = time.time(); seeds = [1510000 + 10000 * ((gen * 7 + i) % 40) for i in range(nseeds)]   # 每代换种子块, 防过拟合具体城
            cands = []; params = {}
            for i in range(pop):
                P_over, V_over = {}, {}
                for k in keys:
                    z = mu[k] + sd[k] * rng.gauss(0, 1); v = math.exp(z); lo, hi = BOUNDS[k]; v = min(hi, max(lo, v))
                    if k in INT_KEYS: v = int(round(v))
                    (V_over if k.startswith('V.') else P_over)[k[2:] if k.startswith('V.') else k] = v
                name = 'dyn_%s_g%d_%02d' % (tag, gen, i); materialize(name, base_prior, P_over, V_over); cands.append(name + '.py'); params[name + '.py'] = (P_over, V_over)
            base_name = 'dyn_%s_base' % tag; materialize(base_name, base_prior, {}, {}); cands.append(base_name + '.py')
            res = evaluate(pool, cands, seeds, groups)
            ranked = sorted([c for c in cands if c != base_name + '.py'], key=lambda c: -res[c]['score'])
            el = ranked[:elite]
            for k in keys:
                zs = []
                for c in el:
                    P_over, V_over = params[c]; v = V_over[k[2:]] if k.startswith('V.') else P_over[k]; zs.append(math.log(max(1e-3, float(v))))
                em = sum(zs) / len(zs); es = max(0.05, (sum((z - em) ** 2 for z in zs) / len(zs)) ** 0.5)
                mu[k] = 0.7 * mu[k] + 0.3 * em; sd[k] = 0.7 * sd[k] + 0.3 * es
            best = ranked[0]; bres = res[best]; bbase = res[base_name + '.py']
            rec = {'gen': gen, 'seeds': seeds, 'best': best, 'best_score': bres['score'], 'best_groups': bres['groups'], 'base_score': bbase['score'], 'base_groups': bbase['groups'], 'params': params[best], 'elite_mean': sum(res[c]['score'] for c in el) / len(el), 'secs': round(time.time() - t0)}
            open(log_f, 'a').write(json.dumps(rec, ensure_ascii=False) + '\n')
            print('gen %d (%ds): best %s min组 %.0f (组 %s) | 基线 min组 %.0f | 精英均 %.0f' % (gen, rec['secs'], best, bres['score'], {k: round(v) for k, v in bres['groups'].items()}, bbase['score'], rec['elite_mean']), flush=True)
            # 精英进自家池(最佳响应迭代)
            keep = 'dyn_%s_elite_g%d' % (tag, gen); materialize(keep, base_prior, *params[best]); self_pool.append(keep + '.py'); groups['self'] = [_selfbase] + self_pool[-2:]
            json.dump({'mu': mu, 'sd': sd, 'gen': gen + 1, 'self_pool': self_pool, 'keys': keys, 'base': base_prior}, open(state_f, 'w'))
            # 清理非精英候选文件
            for c in cands:
                if c not in el and c != base_name + '.py':
                    try: os.remove(os.path.join(DEV, c))
                    except OSError: pass
if __name__ == '__main__':
    main()
