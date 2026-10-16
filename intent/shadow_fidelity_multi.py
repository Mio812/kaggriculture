# -*- coding: utf-8 -*-
# 0926 对手意图 · 多版本影子(可行性):天梯回放里的每个对手, 用本地公开 agent 副本逐一当「影子」喂对手真实观测, 看哪个版本能逐步复现它。
#   前 144 步市场单 + 单位动作一致率 < 90% 的候选提前放弃;过线的跑满 719 步, 报 144 步起一致率与首个不一致步。
#   用法: python intent/shadow_fidelity_multi.py [ladder 子目录...](默认 56554227 56546500)
import sys, os, json, glob, importlib.util, multiprocessing as mp, collections
DEV = '/home/mio/kaggriculture/dev'; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CANDS = ['ext_tetsutani_step1009_0927.py', 'ext_tetsutani_demand_preserving_turn_sale_timing.py', 'ext_guruprasaathas111_kaggriculture_master_engine_v3.py', 'ext_guru_v5.py', 'ext_tetsu_h25.py',
         'ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py', 'ext_ahmed56.py', 'ext_ahmed54.py', 'ext_ahmed53.py', 'ext_ahmed52.py',
         'ext_ahmedberatozer_kaggriculture_v50_early_yarn_commit.py', 'ext_ahmedberatozer_kaggriculture_v49_funded_sale_timing_and_work.py',
         'ext_ahmedberatozer_kaggriculture_v48_clear_the_queue.py', 'ext_thomas_v13.py', 'ext_thomas2945.py', 'ext_haideptry_the_2965_master_hybrid_engine.py',
         'ext_leoprovorov_a_song_of_ice_and_fire_fixed_flexible.py', 'ext_nihilisticneuralnet_kaggriculture_clone_race_horizon.py',
         'ext_nihilisticneuralnet_kaggriculture_population_robust_economy.py', 'ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py',
         'ext_nathanjacob_kaggriculture_pipe18_six_layers.py', 'ext_pipe16.py', 'ext_v44y4.py', 'ext_lynn2.py', 'ext_fuse1.py']
if os.environ.get('CANDS'): CANDS = os.environ['CANDS'].split(',')     # 0927: 环境变量覆盖候选清单
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
def load(fn, tag):
    spec = importlib.util.spec_from_file_location(tag, os.path.join(DEV, fn)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def one(fp):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: return None
    me = mine[0]; op = 1 - me; ST = J['steps']
    obs = []
    for t in range(719):
        o = json.loads(json.dumps(ST[t][op]['observation'])); o['step'] = t; o['player'] = op; o.setdefault('day', t // 24); o.setdefault('hour', t % 24); obs.append(o)
    act = [norm(ST[t + 1][op].get('action') if t + 1 < len(ST) else None) for t in range(719)]
    res = []
    for i, fn in enumerate(CANDS):
        if not os.path.exists(os.path.join(DEV, fn)): continue
        try: m = load(fn, 'cand%d' % i)
        except Exception as e: res.append((fn, -1, -1, None, 'load:' + repr(e)[:40])); continue
        ok = okm = oku = 0; first = None; n = 0; stopped = False
        for t in range(719):
            try: p = norm(m.agent(json.loads(json.dumps(obs[t])), None))
            except Exception: p = norm(None)
            a = act[t]; em = p[2] == a[2]; eu = p[0] == a[0] and p[1] == a[1]
            n += 1; okm += em; oku += eu
            if not (em and eu) and first is None: first = t
            if t == 143 and (okm / n < 0.9 or oku / n < 0.9): stopped = True; break
        res.append((fn, round(okm / n, 3), round(oku / n, 3), first, 'stop144' if stopped else 'full'))
    fin = ST[-1][0]['observation']['farms']
    return {'ep': os.path.basename(fp)[:9], 'opp': names[op], 'won': fin[me]['money'] > fin[op]['money'], 'res': res}
if __name__ == '__main__':
    subs = sys.argv[1:] or ['56554227', '56546500']
    files = [f for s in subs for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_%s/1*.json' % s))]
    with mp.Pool(8, maxtasksperchild=1) as pool: R = [r for r in pool.map(one, files, chunksize=1) if r]
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_shadow_fidelity_multi.json', 'w'))
    for r in R:
        best = sorted([x for x in r['res'] if x[1] >= 0], key=lambda x: -(x[1] + x[2]))[:2]
        print('%s %-20s %s | 最佳: %s' % (r['ep'], r['opp'][:20], 'W' if r['won'] else 'L',
              ' ; '.join('%s 市场 %.0f%% 单位 %.0f%% 首差 %s %s' % (b[0].replace('ext_', '')[:28], 100 * b[1], 100 * b[2], b[3], b[4]) for b in best)))
