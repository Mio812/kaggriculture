# -*- coding: utf-8 -*-
# 决策点价值数据集(0922, USER「用 RL 补最弱的一环」):把三天来所有「同状态 × 候选 × 对手 × 未来 → 真实终局差额」的强制续跑汇成一张表, 并回放每个上下文到 216 步取观测
#   A) 清单: book_thomas / book_ahmed50(本体 h12)· exec_216_{thomas,ahmed50}(h12)· exec_216_{thomas_v13,ahmed53}(h16)· h2h_h12_thomas2945 神谕(h12)⇒ analysis/rl/valdata/runs.jsonl
#   B) 上下文: 唯一 (body, opp, seed, shops, seat) 回放到 216 步 ⇒ analysis/rl/valdata/ctx/<id>.json(obs_at, 我方/对手前 216 步动作, 状态键)
#   用法: PHASE=A|B [NPROC=8] [LIMIT=0] python rl/valmodel/build_valdata.py
import os, sys, json, glob, hashlib, random, importlib.util, multiprocessing as mp, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
AN = '/mnt/d/kaggle/data/analysis'; DEV = '/home/mio/kaggriculture/dev'; OUT = AN + '/rl/valdata'; os.makedirs(OUT + '/ctx', exist_ok=True)
PHASE = os.environ.get('PHASE', 'A'); NPROC = int(os.environ.get('NPROC', '8')); LIMIT = int(os.environ.get('LIMIT', '0')); STEP = 216
BODY = {'h12': DEV + '/sub_vT7h12_tet.py', 'h16': DEV + '/sub_vT7h16_tet.py'}
OPPF = {'thomas': DEV + '/ext_thomas2945.py', 'v50': DEV + '/ext_ahmed50.py', 'v13': DEV + '/ext_thomas_v13.py', 'v53': DEV + '/ext_ahmed53.py'}
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def eseed(eid): return 1500000 + int(hashlib.md5(eid.encode()).hexdigest()[:6], 16) % 400000
def ctx_id(body, opp, seed, shops, seat): return '%s_%s_%d_%s_%d' % (body, opp, seed, ''.join(s[0] + s[1] for s in shops), seat)


def inventory():
    runs = []
    for wd, body, opp in (('book_thomas', 'h12', 'thomas'), ('book_ahmed50', 'h12', 'v50')):
        for f in glob.glob('%s/%s/*_f[0-9]_*.json' % (AN, wd)):
            x = json.load(open(f)); seat = int(x['eid'].split('|')[0])
            runs.append({'src': wd, 'body': body, 'opp': opp, 'eid': x['eid'], 'seat': seat, 'k': int(x['k']), 'seed': eseed(x['eid']), 'shops': x['shops'], 'rid': int(x['rid']), 'margin': x['margin'], 'won': int(x['won'])})
    for wd, body, opp in (('exec_216_thomas', 'h12', 'thomas'), ('exec_216_ahmed50', 'h12', 'v50'), ('exec_216_thomas_v13', 'h16', 'v13'), ('exec_216_ahmed53', 'h16', 'v53')):
        for f in glob.glob('%s/%s/*.json' % (AN, wd)):
            x = json.load(open(f))
            runs.append({'src': wd, 'body': body, 'opp': opp, 'eid': x['host'], 'seat': int(x['seat']), 'k': int(x['k']), 'seed': int(x['seed']), 'shops': x['shops'], 'rid': int(x['rid']), 'margin': x['margin'], 'won': int(x['won'])})
    d = AN + '/h2h_h12_thomas2945'
    for tf in glob.glob(d + '/*_t216.json'):
        tr = json.load(open(tf)); stem = os.path.basename(tf)[:-10]
        ch = next((x['to'] for x in tr['repicks'] if x['step'] == STEP), None)
        eid = 'pool|%d' % tr['seed']
        if ch is not None: runs.append({'src': 'oracle', 'body': 'h12', 'opp': 'thomas', 'eid': eid, 'seat': tr['seat'], 'k': 0, 'seed': tr['seed'], 'shops': tr['shops'], 'rid': int(ch), 'margin': tr['margin'], 'won': int(tr['won'])})
        for f in glob.glob('%s/%s_o216_*.json' % (d, stem)):
            x = json.load(open(f)); runs.append({'src': 'oracle', 'body': 'h12', 'opp': 'thomas', 'eid': eid, 'seat': tr['seat'], 'k': 0, 'seed': tr['seed'], 'shops': tr['shops'], 'rid': int(x['rid']), 'margin': x['margin'], 'won': int(x['won'])})
    for r in runs: r['ctx'] = ctx_id(r['body'], r['opp'], r['seed'], r['shops'], r['seat'])
    with open(OUT + '/runs.jsonl', 'w') as fh:
        for r in runs: fh.write(json.dumps(r) + '\n')
    ctxs = {r['ctx']: r for r in runs}
    print('runs %d, contexts %d (per src: %s)' % (len(runs), len(ctxs), {s: sum(1 for r in runs if r['src'] == s) for s in sorted(set(r['src'] for r in runs))}))
    return runs, ctxs


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def replay_ctx(r):
    f = '%s/ctx/%s.json' % (OUT, r['ctx'])
    if os.path.exists(f): return f
    import kagsim
    A = load(BODY[r['body']], 'body_' + r['body']); Bm = load(OPPF[r['opp']], 'opp_' + r['opp']); opp_fn = Bm.agent
    try:
        import inspect
        if len(inspect.signature(opp_fn).parameters) == 1: opp_fn = (lambda fn: (lambda o, c=None: fn(o)))(opp_fn)
    except Exception: pass
    try: A._state.clear()
    except Exception: pass
    me = r['seat']; os_ = 1 - me
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed']); my_tape = []; opp_tape = []; obs_at = None
    for t in range(STEP + 1):
        o0 = g.observe(0); o0['step'] = t; o1 = g.observe(1); o1['step'] = t; obs = {0: o0, 1: o1}
        if t == STEP: obs_at = obs[me]; break
        try: a = A.agent(obs[me], None)
        except Exception: a = dict(PASS)
        try: b = opp_fn(obs[os_], None)
        except Exception: b = dict(PASS)
        acts = {me: a, os_: b}; my_tape.append(a); opp_tape.append(b); g.step(acts[0], acts[1])
    kagsim.set_shop_schedule([])
    try: key = A._j1_key(obs_at)
    except Exception: key = None
    rp = [(x['step'], x['from'], x['to']) for x in A._J1.get('repicks', [])]
    json.dump({'ctx': r['ctx'], 'body': r['body'], 'opp': r['opp'], 'seed': r['seed'], 'shops': r['shops'], 'seat': me, 'obs_at': obs_at, 'key': key, 'route': A._state.get('route'), 'repicks': rp, 'my_tape': my_tape, 'opp_tape': opp_tape}, open(f, 'w'))
    return f


if __name__ == '__main__':
    runs, ctxs = inventory()
    if PHASE == 'B':
        todo = [r for c, r in ctxs.items() if not os.path.exists('%s/ctx/%s.json' % (OUT, c))]
        if LIMIT: todo = todo[:LIMIT]
        print('contexts to replay: %d' % len(todo), flush=True); t0 = time.time()
        with mp.Pool(NPROC, maxtasksperchild=6) as pool:
            for i, _ in enumerate(pool.imap_unordered(replay_ctx, todo, chunksize=1)):
                if (i + 1) % 200 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(todo), time.time() - t0), flush=True)
        print('done [%.0fs]' % (time.time() - t0))
