# -*- coding: utf-8 -*-
# 活体 h2h 逐局追踪 + d6 神谕(0920, USER「这个版本太弱了, 再多融合一下」):
#   把我方包与一个反应式公开 agent(thomas/V50/lynn2)按 record_live_pool 同一套 (seed, 店序, 席位) 对打, 记录 ①逐日双方钱 ②终局 telemetry ③再选记录(含 d6 每个候选的 rollout 值);
#   MODE=oracle: 取 d6 再选里 rollout 值最高的 N 个未选候选, 逐个【强制】切过去重打整局(后面的再选照常)⇒ 「库里有没有能赢这局的候选」(库的天花板)与「值模型有没有把它排在前面」(值模型的缺口)分开量。
#   用法: PKG=<我方包> OPP=<对手 agent> [BASE=analysis/panel_thomas_h8] [WHICH=loss|win|all] [MODE=trace|oracle] [N=8] [LIMIT=40] [NPROC=8] python intent/h2h_oracle.py
#   输出: analysis/h2h_<tag>_<opptag>/<idx>_s<seat>.json(trace)与 …/<idx>_s<seat>_oracle.json
import os, sys, json, time, random, itertools, types, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; OPP = os.environ['OPP']; AN = '/mnt/d/kaggle/data/analysis'
TAG = os.path.basename(PKG).replace('sub_vT7', '').replace('_tet.py', '').replace('.py', ''); OTAG = os.path.basename(OPP).replace('ext_', '').replace('.py', '')
BASE = os.environ.get('BASE', ''); WHICH = os.environ.get('WHICH', 'loss'); MODE = os.environ.get('MODE', 'trace'); N = int(os.environ.get('N', '8'))
STEP = int(os.environ.get('STEP', '144')); LIMIT = int(os.environ.get('LIMIT', '40')); NPROC = int(os.environ.get('NPROC', '8')); OUT = '%s/h2h_%s_%s' % (AN, TAG, OTAG)
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
HOOK_A = "        v = value(rid); ne += 1\n"
HOOK_A2 = "        v = value(rid); ne += 1; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n"
HOOK_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best,"
HOOK_B2 = "    best = _J1.get('force', {}).get(step, best)\n" + HOOK_B


def jobs_like_pool():
    rng = random.Random(915); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(4):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = 3000001 + idx
            jobs.append((idx, seed, shops, idx % 2)); idx += 1
    return jobs


NEW_A = "        v = value(rid); ne += 1; _vals[rid] = v\n"                     # 0926: h20 起的包(主再选多了 _vals), 旧钩子会注到另一个不用的函数上
NEW_A2 = "        v = value(rid); ne += 1; _vals[rid] = v; _J1.setdefault('vals', {}).setdefault(step, {})[rid] = v\n"
NEW_B = "    _J1.setdefault('repicks', []).append({'step': step, 'from': cur, 'to': best, 'cands': len(cands), 'evaluated': ne, 'value': bestv,"
NEW_B2 = "    best = _J1.get('force', {}).get(step, best)\n" + NEW_B


def load_ours(path):
    txt = open(path, encoding='utf-8').read()
    if NEW_A in txt and txt.count(NEW_B) == 1:
        txt = txt.replace(NEW_A, NEW_A2, 1).replace(NEW_B, NEW_B2, 1)
    else:
        assert HOOK_A in txt and HOOK_B in txt, '包里找不到再选钩子行'
        txt = txt.replace(HOOK_A, HOOK_A2, 1).replace(HOOK_B, HOOK_B2, 1)
    mod = types.ModuleType('ours_oracle'); mod.__file__ = path; sys.modules['ours_oracle'] = mod
    exec(compile(txt, path, 'exec'), mod.__dict__)
    for kv in os.environ.get('OVERRIDE', '').split(','):   # 0923: 打包后 env 已固化 ⇒ 加载后覆盖(如 OVERRIDE=J1C_BUDGET=2.0)
        if '=' in kv:
            k_, v_ = kv.split('=', 1)
            try: setattr(mod, k_.strip(), type(getattr(mod, k_.strip()))(v_))
            except Exception: pass
    cs = [v for v in mod.__dict__.values() if callable(v) and getattr(v, '__name__', '') == 'agent']
    return mod


def load_opp(path):
    import importlib.util
    spec = importlib.util.spec_from_file_location('opp_oracle', path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    fn = m.agent
    try:
        import inspect
        if len(inspect.signature(fn).parameters) == 1: return lambda o, c=None: fn(o)
    except Exception: pass
    return fn


def play(seed, shops, opp_seat, force=None, opp_path=None):
    import kagsim
    A = load_ours(PKG); opp = load_opp(opp_path or OPP); me = 1 - opp_seat   # 0924: opp_path 可逐局换对手(对手混合 book)
    try: A._state.clear()
    except Exception: pass
    A._J1['force'] = dict(force or {}); A._J1.pop('repicks', None); A._J1.pop('vals', None)
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); daily = []; opp_tape = []; my_tape = []; obs_at = None
    for t in range(719):
        if t % 24 == 0:
            f = g.observe(0)['farms']; daily.append((f[me]['money'], f[opp_seat]['money']))
        o0 = g.observe(0); o0['step'] = t; o1 = g.observe(1); o1['step'] = t; obs = {0: o0, 1: o1}
        if t == STEP: obs_at = json.loads(json.dumps(obs[me]))
        try: a = A.agent(obs[me], None)
        except Exception: a = dict(PASS)
        try: b = opp(obs[opp_seat], None)
        except Exception: b = dict(PASS)
        acts = {me: a, opp_seat: b}; opp_tape.append(b); my_tape.append(a); g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; daily.append((f[me]['money'], f[opp_seat]['money']))
    tm = g.telemetry(me); to = g.telemetry(opp_seat); kagsim.set_shop_schedule([])
    try: key_at = A._j1_key(obs_at) if obs_at else None
    except Exception: key_at = None
    rp = A._J1.get('repicks', []); vals = {int(s): {int(k): float(v) for k, v in d.items()} for s, d in (A._J1.get('vals') or {}).items()}
    return {'seed': seed, 'shops': shops, 'seat': me, 'money': f[me]['money'], 'opp_money': f[opp_seat]['money'], 'margin': f[me]['money'] - f[opp_seat]['money'], 'won': int(f[me]['money'] > f[opp_seat]['money']),
            'daily': daily, 'tele': tm, 'opp_tele': to, 'repicks': rp, 'vals': vals, 'force': force, 'obs_at': obs_at, 'key_at': key_at, 'opp_tape': opp_tape, 'my_tape': my_tape, 'route_at': (A._state.get('route') if hasattr(A, '_state') else None)}


def trace_job(j):
    idx, seed, shops, opp_seat = j; f = '%s/%03d_s%d_t%d.json' % (OUT, idx, 1 - opp_seat, STEP)
    if os.path.exists(f): return json.load(open(f))
    r = play(seed, shops, opp_seat); r['idx'] = idx; json.dump(r, open(f, 'w')); return r


def ofile(idx, seat, rid):
    return '%s/%03d_s%d_o%d_%d.json' % (OUT, idx, seat, STEP, rid)


def oracle_job(args):
    j, rid = args; idx, seed, shops, opp_seat = j
    r = play(seed, shops, opp_seat, force={STEP: rid}); r['idx'] = idx
    x = {'idx': idx, 'seat': 1 - opp_seat, 'rid': rid, 'margin': r['margin'], 'won': r['won'], 'repicks': r['repicks'], 'daily': r['daily']}
    json.dump(x, open(ofile(idx, 1 - opp_seat, rid), 'w')); return x


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); jobs = jobs_like_pool()
    if BASE:
        import glob
        sel = set()
        for f in glob.glob(BASE + '/*.json'):
            r = json.load(open(f)); ours_won = not r['won']
            if WHICH == 'all' or (WHICH == 'loss' and not ours_won) or (WHICH == 'win' and ours_won): sel.add((r['seed'], int(r['seat'])))
        jobs = [j for j in jobs if (j[1], j[3]) in sel]
    jobs = jobs[:LIMIT]; t0 = time.time()
    print('h2h %s vs %s: %d 局 (%s)  MODE=%s' % (TAG, OTAG, len(jobs), WHICH, MODE), flush=True)
    with mp.Pool(NPROC, maxtasksperchild=4) as pool: tr = pool.map(trace_job, jobs, chunksize=1)
    w = sum(r['won'] for r in tr); print('  追踪: 我方胜 %d/%d 均差 %+.0f [%.0fs]' % (w, len(tr), sum(r['margin'] for r in tr) / max(1, len(tr)), time.time() - t0), flush=True)
    if MODE == 'oracle':
        import glob
        tasks = []; plan = {}
        for j, r in zip(jobs, tr):
            chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
            vals = (r.get('vals') or {}); vals = vals.get(str(STEP), vals.get(STEP, {}))
            top = sorted(vals.items(), key=lambda kv: -kv[1]); top = [int(rid) for rid, v in top if int(rid) != chosen][:N]
            plan[(j[0], 1 - j[3])] = top
            for rid in top:
                if not os.path.exists(ofile(j[0], 1 - j[3], rid)): tasks.append((j, rid))
        print('  神谕: %d 个强制续跑任务待跑(每局最多 %d 个候选)' % (len(tasks), N), flush=True)
        if tasks:
            with mp.Pool(NPROC, maxtasksperchild=4) as pool: pool.map(oracle_job, tasks, chunksize=1)
        base_w = orc_w = n = 0; gains = []; anyw = 0
        for j, r in zip(jobs, tr):
            xs = [json.load(open(ofile(j[0], 1 - j[3], rid))) for rid in plan[(j[0], 1 - j[3])] if os.path.exists(ofile(j[0], 1 - j[3], rid))]
            if not xs: continue
            n += 1; base_w += r['won']; best = max([r['margin']] + [x['margin'] for x in xs]); orc_w += int(best > 0); gains.append(best - r['margin']); anyw += int(any(x['won'] for x in xs))
            print('   局 %03d s%d: 基线 %+6.0f(%s) | 候选 %d: 最好 %+6.0f 赢 %d/%d | 按值序: %s' % (j[0], 1 - j[3], r['margin'], '胜' if r['won'] else '负', len(xs), max(x['margin'] for x in xs), sum(x['won'] for x in xs), len(xs),
                  ' '.join('%s%+.1fk' % ('*' if x['won'] else '', x['margin'] / 1000) for x in xs)), flush=True)
        if n: print('  神谕汇总 %d 局: 基线胜 %d → 任一候选能赢 %d(最优候选相对基线均 %+.0f)  [%.0fs]' % (n, base_w, anyw, sum(gains) / n, time.time() - t0))
