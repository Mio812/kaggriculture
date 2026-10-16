# -*- coding: utf-8 -*-
# 决策点价值数据集 · 特征(0922):对 runs.jsonl 每条 (上下文, 候选) 算
#   上下文特征(席位/三店/对手血统/本体/216 步我方钱与库存/双方农田格数/市场库存价格/状态键)+ 候选带内容(216 步后 种植/畜/地/雇/卖/肥)+ 带元数据
#   + rollout 值特征(原始带 vs 表模型 / vs 活体库血统匹配模型, 各 胜率 & 均差, S=8 未来)⇒ analysis/rl/valdata/features.csv
#   用法: [NPROC=8] python rl/valmodel/valdata_features.py
import os, sys, json, glob, types, random, collections, multiprocessing as mp, time, csv
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
AN = '/mnt/d/kaggle/data/analysis'; DEV = '/home/mio/kaggriculture/dev'; OUT = AN + '/rl/valdata'; IDX = '/mnt/d/kaggle/data/index'
NPROC = int(os.environ.get('NPROC', '8')); S = int(os.environ.get('S', '8')); STEP = 216
PKG = DEV + '/sub_vT7h12_tet.py'; LIVE_PATH = IDX + '/live_opp_lib_v4.json'
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
CROPS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON']; ANIMALS = ['COW', 'SHEEP', 'CHICKEN']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
LIN_OF = {'thomas': 'thomas', 'v13': 'thomas', 'v50': 'ahmed', 'v53': 'ahmed'}
_G = {}


def init():
    if _G: return
    txt = open(PKG, encoding='utf-8').read(); mod = types.ModuleType('ours_vf'); mod.__file__ = PKG; sys.modules['ours_vf'] = mod; exec(compile(txt, PKG, 'exec'), mod.__dict__)
    m, c = mod._j1_engine(); mod._corpus_load()
    _G['A'] = mod; _G['m'] = m; _G['c'] = c; _G['live'] = json.load(open(LIVE_PATH)); _G['enc'] = {}; _G['lenc'] = {}


def tape_feats(A, rid):
    if rid >= 10000: A._corpus_get(rid)
    T = A._j1_full_route(rid); f = collections.Counter()
    for t in range(STEP, min(719, len(T))):
        a = T[t] or {}
        for u in [a.get('farmer') or []] + list(a.get('hands') or []):
            if not u: continue
            op = u[0]
            if op == 'PLANT' and len(u) > 1: f['plant_' + str(u[1])] += 1
            elif op in ('WATER', 'FERTILIZE', 'HARVEST', 'CARE', 'FEED'): f[op] += 1
        for o in a.get('market') or []:
            if not o: continue
            if o[0] == 'BUY_ANIMAL' and len(o) > 2: f['buy_' + str(o[1])] += int(o[2])
            elif o[0] == 'BUY_LAND': f['buy_land'] += 1
            elif o[0] == 'SELL' and len(o) > 2: f['sell_' + str(o[1])] += int(o[2])
            elif o[0] == 'BUY_PRODUCT' and len(o) > 2: f['buyp_' + str(o[1])] += int(o[2])
            elif o[0] == 'HIRE': f['hire'] += int(o[1]) if len(o) > 1 and str(o[1]).isdigit() else 1
    meta = (A._CORPUS.get('meta') or {}).get(rid) or {}
    out = {'is_route': int(rid < 10000), 'tape_bank': float(meta.get('bank') or 0), 'tape_fwr': float(meta.get('fwr') or 0)}
    for cr in CROPS: out['plant_' + cr] = f.get('plant_' + cr, 0)
    for an in ANIMALS: out['buy_' + an] = f.get('buy_' + an, 0)
    for it in ITEMS: out['sell_' + it] = f.get('sell_' + it, 0)
    for k in ('WATER', 'FERTILIZE', 'HARVEST', 'CARE', 'FEED', 'buy_land', 'hire', 'buyp_WHEAT', 'buyp_FERTILIZER'): out[k] = f.get(k, 0)
    return out


def ctx_feats(cx):
    obs = cx['obs_at']; me = cx['seat']; fm = obs['farms'][me]; fo = obs['farms'][1 - me]
    out = {'seat': me, 'body_h16': int(cx['body'] == 'h16'), 'opp_' + cx['opp']: 1, 'lin_' + LIN_OF[cx['opp']]: 1, 'money': float(fm.get('money') or 0), 'opp_money': float(fo.get('money') or 0)}
    for i, s in enumerate(cx['shops'][:3]): out['shop%d_%s' % (i, s)] = 1
    for s in SHOPS: out['n_' + s + '_3'] = cx['shops'][:3].count(s)
    pv = obs.get('private') or {}; shed = pv.get('shed') or {}; seeds = pv.get('seeds') or {}
    for it in ITEMS: out['inv_' + it] = float(shed.get(it, 0) or 0)
    for cr in CROPS: out['seed_' + cr] = float(seeds.get(cr, 0) or 0)
    out['n_hands'] = len(fm.get('hands') or []); out['quads'] = len(fm.get('unlocked_quadrants') or []); out['op_quads'] = len(fo.get('unlocked_quadrants') or [])
    mk = (obs.get('market') or {}); mi = mk.get('inventory') or {}; mp_ = mk.get('prices') or mk.get('price') or {}
    for it in ITEMS: out['mkt_inv_' + it] = float(mi.get(it, 0) or 0); out['mkt_px_' + it] = float(mp_.get(it, 0) or 0) if isinstance(mp_, dict) else 0.0
    def tiles(farm, pre):
        cnt = collections.Counter()
        for row in farm.get('tiles') or []:
            for cll in row:
                if isinstance(cll, dict):
                    kd = cll.get('kind')
                    if kd == 'ANIMAL' or cll.get('animal'): cnt['a_' + str(cll.get('animal'))] += 1; cnt['unfed'] += int((cll.get('consecutive_unfed') or 0) > 0)
                    elif kd == 'PLANT' or cll.get('crop'): cnt['c_' + str(cll.get('crop'))] += 1; cnt['unwatered'] += int((cll.get('consecutive_unwatered') or 0) > 0)
                    elif kd == 'WEED': cnt['weed'] += 1
                    elif kd == 'LOCKED': cnt['locked'] += 1
                    else: cnt['empty'] += 1
                elif isinstance(cll, str):
                    if cll == 'LOCKED': cnt['locked'] += 1
                    else: cnt['empty'] += 1
        for cr in CROPS: out[pre + 'c_' + cr] = cnt.get('c_' + cr, 0)
        for an in ANIMALS: out[pre + 'a_' + an] = cnt.get('a_' + an, 0)
        out[pre + 'empty'] = cnt.get('empty', 0); out[pre + 'locked'] = cnt.get('locked', 0); out[pre + 'weed'] = cnt.get('weed', 0); out[pre + 'unfed'] = cnt.get('unfed', 0); out[pre + 'unwatered'] = cnt.get('unwatered', 0)
    tiles(fm, 'my_'); tiles(fo, 'op_')
    out['key'] = (cx.get('key') or 'none')[:10]
    return out


def roll_feats(cx, rids):
    """同一上下文下所有候选的 rollout 值(共享 S_est / 模型 / 未来)"""
    init(); A, m, c = _G['A'], _G['m'], _G['c']; obs = cx['obs_at']; my = cx['seat']
    S_est = m.encode_state(obs, my, c, obs.get('private')); REC = c['REC']; off = STEP * REC; n = 719 - STEP
    shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])
    rng = random.Random(STEP * 7919 + sum(m.SHOPS.index(x) for x in shops if x in m.SHOPS)); futs = [list(shops) + [rng.choice(m.SHOPS) for _ in range(8 - len(shops))] for _ in range(S)]
    table_pick = A._resolve_pick(A.TABLE.get(tuple(shops[:2]), 0)); tc = (A._R.get('tape_cands') or {}).get('|'.join(shops[:2]), [])
    ids = [table_pick] + [int(x.get('id')) for x in tc] + [0]; seen = []
    for i in ids:
        if i in A.ROUTES and i not in seen: seen.append(i)
    def enc(rid):
        if rid not in _G['enc']:
            if rid >= 10000: A._corpus_get(rid)
            _G['enc'][rid] = m.encode_tape(A._j1_full_route(rid), 719, c)
        return _G['enc'][rid]
    table_models = [enc(i) for i in seen[:3]]
    L = _G['live']; lin = LIN_OF[cx['opp']]; key3 = '%s|%s|%s|%d' % (shops[0], shops[1], shops[2], 1 - my) if len(shops) >= 3 else None
    idxs = [i for i in (L['index'].get(key3) or []) if L['tapes'][i]['lin'] == lin] if key3 else []
    if len(idxs) < 3: idxs += [i for i in (L['index'].get('%s|%s|%d' % (shops[0], shops[1], 1 - my)) or []) if L['tapes'][i]['lin'] == lin and i not in idxs]
    live_models = []
    for i in idxs[:3]:
        if i not in _G['lenc']:
            import zlib, base64
            tp = json.loads(zlib.decompress(base64.b64decode(L['tapes'][i]['z'])).decode('utf-8')); fr = int(L.get('from', 0) or 0)
            _G['lenc'][i] = m.encode_tape(([PASS] * fr + list(tp)) if fr else tp, 719, c)
        live_models.append(_G['lenc'][i])
    def value(cand, models):
        tot = 0.0; k = 0; w = 0
        for B in models:
            for sh in futs:
                m.set_shop_schedule(sh); Lg = m.Lite(1); Lg.set_flat(S_est, 0)
                a, b = (cand, B) if my == 0 else (B, cand)
                m0, m1, _ = Lg.rollout(a[off:], b[off:], n); mg = (m0 - m1) if my == 0 else (m1 - m0); tot += mg; k += 1; w += mg > 0
        m.set_shop_schedule([])
        return (w / max(1, k), tot / max(1, k))
    out = {}
    for rid in rids:
        cand = enc(rid); wt, mt = value(cand, table_models); wl, ml = value(cand, live_models) if live_models else (float('nan'), float('nan'))
        out[rid] = {'ro_tab_win': wt, 'ro_tab_mg': mt, 'ro_live_win': wl, 'ro_live_mg': ml}
    return out


def work(args):
    ctx, rows = args
    f = '%s/ctx/%s.json' % (OUT, ctx)
    if not os.path.exists(f): return []
    init(); A = _G['A']; cx = json.load(open(f))
    try: cf = ctx_feats(cx)
    except Exception as e: return [{'_err': 'ctx %s' % str(e)[:60], 'ctx': ctx}]
    rids = sorted({r['rid'] for r in rows})
    try: rf = roll_feats(cx, rids)
    except Exception as e: rf = {}; cf['_roll_err'] = str(e)[:60]
    out = []
    for r in rows:
        d = dict(r); d.update(cf); d.update(rf.get(r['rid'], {}))
        try: d.update(tape_feats(A, r['rid']))
        except Exception as e: d['_tape_err'] = str(e)[:40]
        out.append(d)
    return out


if __name__ == '__main__':
    runs = [json.loads(l) for l in open(OUT + '/runs.jsonl')]
    by = collections.defaultdict(list)
    for r in runs: by[r['ctx']].append(r)
    tasks = [(c, rows) for c, rows in by.items() if os.path.exists('%s/ctx/%s.json' % (OUT, c))]
    print('contexts with obs: %d / %d, runs %d' % (len(tasks), len(by), sum(len(rows) for _, rows in tasks)), flush=True); t0 = time.time()
    rows_out = []
    with mp.Pool(NPROC, maxtasksperchild=50) as pool:
        for i, res in enumerate(pool.imap_unordered(work, tasks, chunksize=4)):
            rows_out.extend(res)
            if (i + 1) % 400 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(tasks), time.time() - t0), flush=True)
    keys = sorted({k for r in rows_out for k in r if not isinstance(r[k], (list, dict))})
    with open(OUT + '/features.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction='ignore'); w.writeheader()
        for r in rows_out: w.writerow({k: r.get(k, '') for k in keys})
    errs = sum(1 for r in rows_out if '_err' in r or '_roll_err' in r or '_tape_err' in r)
    print('features.csv: %d rows, %d cols, errors %d [%.0fs]' % (len(rows_out), len(keys), errs, time.time() - t0))
