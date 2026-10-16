# keiz 解剖: 从回放 JSON 逐位重放到 kagsim(同 seed + 双席录制动作流) -> 精确 telemetry + 逐小时台账
# 口径与 executor_lab/p1_walk.py 完全一致(单位-小时分类 / MOVE 归给下一次 ACT / 日界清 pending),
# 经济口径与 tools/replay_exact.py 一致但改用引擎 telemetry 逐步差分(精确, 不用差分估计).
# 只读: 不改 dev/ 与 cppsim/.
import os, sys, json, glob, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim

OUT = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
os.makedirs(OUT, exist_ok=True)
TEAM = sys.argv[1] if len(sys.argv) > 1 else 'keiz'
EPS = sys.argv[2:] if len(sys.argv) > 2 else None

MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
ANIMALS = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}
SEEDP = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
LANDP = [1000, 2000, 4000]
SNAPD = (0, 3, 5, 7, 10, 14, 20, 28)


def dshed(xy):
    return min(abs(xy[0] - a) + abs(xy[1] - b) for a, b in SHED)


def run(path):
    rep = json.load(open(path, encoding='utf-8'))
    info = rep.get('info') or {}
    names = info.get('TeamNames') or []
    if isinstance(names, str):
        names = eval(names)
    if TEAM not in names:
        return None
    me = names.index(TEAM)
    seed = int(info['seed'])
    steps = rep['steps']
    fin_rep = [steps[-1][0]['observation']['farms'][p]['money'] for p in (0, 1)]

    def act_of(si, seat):
        j = si + 1
        st = steps[j][seat] if j < len(steps) and isinstance(steps[j][seat], dict) else {}
        a = st.get('action')
        return a if isinstance(a, dict) else {'farmer': ['PASS'], 'hands': [], 'market': []}

    g = kagsim.Game(seed)
    R = {0: blank(), 1: blank()}
    pending = {0: {}, 1: {}}
    ptel = [g.telemetry(0), g.telemetry(1)]
    for si in range(719):
        d, h = divmod(si, 24)
        o = [g.observe(0), g.observe(1)]
        A = [act_of(si, 0), act_of(si, 1)]
        pre_shed = [dict(o[p]['private']['shed']) for p in (0, 1)]
        pre_seeds = [dict(o[p]['private']['seeds']) for p in (0, 1)]
        pre_quad = [len(o[p]['farms'][p]['unlocked_quadrants']) for p in (0, 1)]
        px = dict(o[0]['market']['prices'])
        minv = dict(o[0]['market']['inventory'])
        for p in (0, 1):
            r = R[p]
            f = o[p]['farms'][p]
            pos = [tuple(f['farmer'])] + [tuple(x) for x in f['hands']]
            act = A[p]
            if h == 0:
                pending[p] = {}
            ops = [act.get('farmer')] + list(act.get('hands') or [])
            pend = pending[p]
            for ui, u in enumerate(ops):
                if not u:
                    r['uh']['PASS'] += 1
                    pend.pop(ui, None)
                    continue
                k = u[0]
                if k in MOVES:
                    pend[ui] = pend.get(ui, 0) + 1
                elif k == 'PASS':
                    n = pend.pop(ui, 0)
                    r['uh']['PASS'] += 1
                    if n:
                        r['uh']['MOVE:ABORTED'] += n
                        r['trips']['ABORTED'].append(n)
                else:
                    n = pend.pop(ui, 0)
                    r['uh']['ACT:' + k] += 1
                    r['act_day'][d][k] += 1
                    if n:
                        r['uh']['MOVE:' + k] += n
                        r['trips'][k].append(n)
                        if ui < len(pos) and pos[ui] in SHED:
                            r['shed'][k].append(n)
                    else:
                        r['trips'][k].append(0)
                        if ui < len(pos) and pos[ui] in SHED:
                            r['shed'][k].append(0)
                    if k.startswith('BUILD') and ui < len(pos):
                        r['builds'].append({'day': d, 'hour': h, 'kind': k, 'tile': list(pos[ui]), 'dshed': dshed(pos[ui])})
                    if k == 'PLANT' and len(u) > 1:
                        r['plant_day'][d][str(u[1])] += 1
                    if k == 'PLACE' and len(u) > 1:
                        r['place_day'][d][str(u[1])] += 1
                    if k == 'HARVEST' and ui < len(pos):
                        tl = f['tiles'][pos[ui][1]][pos[ui][0]]
                        if isinstance(tl, dict):
                            nm = tl.get('crop') or tl.get('animal') or '?'
                            r['harv'][str(nm)] += 1
                            r['harv_units'][str(nm)] += tl.get('yield_units', 0) or 0
            # 市场单(意图, 非成交)
            for mo in (act.get('market') or []):
                if not mo:
                    continue
                op = mo[0]
                q = 0
                if len(mo) >= 3:
                    try:
                        q = int(mo[2])
                    except Exception:
                        q = 0
                r['ord'][op] += 1
                if op == 'SELL':
                    r['ord_sell_q'][str(mo[1])] += q
                    r['ord_sell_hour'][h] += q
                elif op == 'BUY_PRODUCT':
                    r['ord_buy_q'][str(mo[1])] += q
            r['orders_len'][len(act.get('market') or [])] += 1
        g.step(A[0], A[1])
        tel = [g.telemetry(0), g.telemetry(1)]
        n = [g.observe(0), g.observe(1)]
        for p in (0, 1):
            r = R[p]
            t0, t1 = ptel[p], tel[p]
            sold_h = {it: t1['sold_by_item'][it] - t0['sold_by_item'][it] for it in ITEMS}
            prod_h = {it: t1['produced_by_item'][it] - t0['produced_by_item'][it] for it in ITEMS}
            disc_h = {it: t1['discarded_by_item'][it] - t0['discarded_by_item'][it] for it in ITEMS}
            rev_h = t1['sell_revenue'] - t0['sell_revenue']
            spd_h = t1['total_spend'] - t0['total_spend']
            hir_h = t1['hire_paid'] - t0['hire_paid']
            for it in ITEMS:
                if sold_h[it]:
                    r['sold'][it] += sold_h[it]
                    r['sold_day'][d][it] += sold_h[it]
                    r['sold_hour'][it][h] += sold_h[it]
                if prod_h[it]:
                    r['prod'][it] += prod_h[it]
                    r['prod_day'][d][it] += prod_h[it]
                    r['prod_hour'][it][h] += prod_h[it]
                if disc_h[it]:
                    r['disc'][it] += disc_h[it]
            r['rev_day'][d] += rev_h
            r['spend_day'][d] += spd_h
            r['hire_day'][d] += hir_h
            # 价格/持仓/成交 逐小时(只存必要的, 用于市场行为)
            r['mkt'].append({'d': d, 'h': h, 'px': {it: px[it] for it in ITEMS},
                             'inv': {it: minv[it] for it in ITEMS},
                             'shed': {it: pre_shed[p].get(it, 0) for it in ITEMS},
                             'sold': {it: sold_h[it] for it in ITEMS if sold_h[it]},
                             'prod': {it: prod_h[it] for it in ITEMS if prod_h[it]},
                             'rev': rev_h})
            # 支出分类(数量 x 固定价)
            aft_seeds = n[p]['private']['seeds']
            aft_shed = n[p]['private']['shed']
            aft_quad = len(n[p]['farms'][p]['unlocked_quadrants'])
            planted = collections.Counter()
            placed = collections.Counter()
            for u in [A[p].get('farmer')] + list(A[p].get('hands') or []):
                if u and u[0] == 'PLANT' and len(u) > 1:
                    planted[str(u[1])] += 1
                if u and u[0] == 'PLACE' and len(u) > 1:
                    placed[str(u[1])] += 1
            for c, pr in SEEDP.items():
                b = aft_seeds.get(c, 0) - pre_seeds[p].get(c, 0) + planted[c]
                if b > 0:
                    r['buy_seed'][c] += b
                    r['spend_cat']['seeds'] += b * pr
            for a_, pr in ANIMALS.items():
                b = aft_shed.get(a_, 0) - pre_shed[p].get(a_, 0) + placed[a_]
                if b > 0:
                    r['buy_animal'][a_] += b
                    r['spend_cat']['animals'] += b * pr
            if aft_quad > pre_quad[p]:
                for k_ in range(pre_quad[p] - 1, aft_quad - 1):
                    r['spend_cat']['land'] += LANDP[k_]
                    r['land_day'].append(d)
            r['spend_cat']['hire'] += hir_h
            r['spend_cat']['total'] += spd_h
            # 买入产品件数(仓平衡): bought = after - before - adds + takes + sold + discarded
            invs = o[p]['private']['inventories']
            adds = collections.Counter()
            takes = collections.Counter()
            night = (h == 23)
            for ui, u in enumerate([A[p].get('farmer')] + list(A[p].get('hands') or [])):
                if ui >= len(invs):
                    continue
                if night or (u and u[0] == 'DROP'):
                    for k2, v2 in invs[ui].items():
                        adds[k2] += v2
                if u and u[0] == 'PICKUP' and len(u) >= 3:
                    takes[u[1]] += int(u[2])
            for it in ('WHEAT', 'FERTILIZER'):
                b = aft_shed.get(it, 0) - pre_shed[p].get(it, 0) - adds.get(it, 0) + takes.get(it, 0) + sold_h[it] + disc_h[it]
                if b > 0:
                    r['buy_prod'][it] += b
            # 日快照
            if h == 12:
                snap(r, o[p]['farms'][p], o[p]['private'], d)
            if h == 23:
                r['money_end'][d] = n[p]['farms'][p]['money']
        ptel = tel
    for p in (0, 1):
        for ui, k in pending[p].items():
            R[p]['uh']['MOVE:UNRESOLVED'] += k
    fin_sim = [g.observe(p)['farms'][p]['money'] for p in (0, 1)]
    exact = all(abs(fin_sim[p] - fin_rep[p]) < 0.5 for p in (0, 1))
    out = {'ep': os.path.basename(path).split('.')[0], 'seed': seed, 'me': me,
           'names': names, 'exact': exact, 'final_rep': fin_rep, 'final_sim': fin_sim,
           'tel': {str(p): g.telemetry(p) for p in (0, 1)}}
    for p in (0, 1):
        out['seat' + str(p)] = pack(R[p])
    return out


def blank():
    return {'uh': collections.Counter(), 'trips': collections.defaultdict(list), 'shed': collections.defaultdict(list),
            'builds': [], 'harv': collections.Counter(), 'harv_units': collections.Counter(),
            'act_day': collections.defaultdict(collections.Counter),
            'plant_day': collections.defaultdict(collections.Counter),
            'place_day': collections.defaultdict(collections.Counter),
            'sold': collections.Counter(), 'prod': collections.Counter(), 'disc': collections.Counter(),
            'sold_day': collections.defaultdict(collections.Counter), 'prod_day': collections.defaultdict(collections.Counter),
            'sold_hour': collections.defaultdict(collections.Counter), 'prod_hour': collections.defaultdict(collections.Counter),
            'rev_day': collections.Counter(), 'spend_day': collections.Counter(), 'hire_day': collections.Counter(),
            'spend_cat': collections.Counter(), 'buy_seed': collections.Counter(), 'buy_animal': collections.Counter(),
            'buy_prod': collections.Counter(), 'land_day': [], 'snap': {}, 'money_end': {},
            'ord': collections.Counter(), 'ord_sell_q': collections.Counter(), 'ord_buy_q': collections.Counter(),
            'ord_sell_hour': collections.Counter(), 'orders_len': collections.Counter(), 'mkt': [], 'hold_px': []}


def snap(r, f, priv, d):
    c = collections.Counter()
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('animal'):
                    c[t['animal']] += 1
                elif t.get('kind') == 'PLANT':
                    c['C_' + str(t.get('crop'))] += 1
                elif t.get('kind') == 'WEED':
                    c['WEED'] += 1
                elif t.get('kind') == 'PASTURE':
                    c['EMPTY_PASTURE'] += 1
                elif t.get('kind') == 'COOP':
                    c['EMPTY_COOP'] += 1
            elif t is None:
                c['FREE'] += 1
    r['snap'][d] = {'money': f['money'], 'hands': len(f.get('hands') or []), 'quad': len(f.get('unlocked_quadrants') or []),
                    'tiles': dict(c), 'shed_total': sum(priv['shed'].values()),
                    'shed': {k: v for k, v in priv['shed'].items() if v},
                    'seeds': {k: v for k, v in priv['seeds'].items() if v}}


def pack(r):
    o = {}
    for k, v in r.items():
        if isinstance(v, collections.Counter):
            o[k] = dict(v)
        elif isinstance(v, collections.defaultdict):
            o[k] = {str(a): (dict(b) if isinstance(b, collections.Counter) else b) for a, b in v.items()}
        elif isinstance(v, dict):
            o[k] = {str(a): b for a, b in v.items()}
        else:
            o[k] = v
    return o


files = EPS or sorted(glob.glob('/mnt/d/kaggle/data/live_gold/*.json'))
n = 0
for f in files:
    if not f.endswith('.json'):
        f = '/mnt/d/kaggle/data/live_gold/%s.json' % f
    try:
        res = run(f)
    except Exception as e:
        print('ERR', f, type(e).__name__, e)
        continue
    if not res:
        continue
    json.dump(res, open(os.path.join(OUT, res['ep'] + '.json'), 'w'))
    n += 1
    print('%s seed=%s seat=%d(%s) vs %s exact=%s final=%s' % (res['ep'], res['seed'], res['me'], TEAM,
          res['names'][1 - res['me']], res['exact'], [round(x) for x in res['final_rep']]))
print('wrote %d -> %s' % (n, OUT))
