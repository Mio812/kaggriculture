# -*- coding: utf-8 -*-
# 0929 USER「做吧, 把规则成套提炼出来」:高分选手「状态 → 决策」规则的原始特征, 每局每席一行(JSONL)。
#   一次读局、流式累计:资金曲线 / 畜群(种 × 日)/ 栏位 / 作物(种 × 日)/ 施肥覆盖 / 地块 / 雇工与单位 / 动作构成 /
#   市场(卖出件数 × 卖时价 ÷ 基准价、买麦买肥、买种、买畜、买地请求, 按日)/ 店序(按日)。
#   来源:top = 日包(双方 ≥ 2800 的顶端局, 两席)· sub = 我方天梯回放(我方席 + 天梯对手席)· sim = 本地 kagsim(我方包 vs 对手, 记我方席)。
#   用法: python intent/rule_extract.py top <manifest.csv> <N> <out.jsonl>
#         python intent/rule_extract.py sub <sub,...> <out.jsonl>
#         OPPS=a.py,b.py K=... python intent/rule_extract.py sim <our_pkg.py> <N> <out.jsonl>
import sys, os, json, csv, collections, random, importlib.util, multiprocessing as mp

PRODUCTS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
BASE = {'WHEAT': 25, 'CARROT': 35, 'TOMATO': 60, 'STRAWBERRY': 120, 'MELON': 250, 'EGG': 50, 'MILK': 160, 'WOOL': 200, 'FERTILIZER': 100}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
SNAP_DAYS = (1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 29)
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']


def snapshot(ob, s, day):
    f = ob['farms'][s]; r = {'money': f['money'], 'quads': len(f.get('unlocked_quadrants') or []), 'units': 1 + len(f.get('hands') or [])}
    an = collections.Counter(); cr = collections.Counter(); pen = collections.Counter(); fert = 0; weed = 0; empty = 0; ncrop = 0
    for row in f['tiles']:
        for t in row:
            if t is None: empty += 1; continue
            if not isinstance(t, dict): continue
            k = t.get('kind')
            if k in ('PASTURE', 'COOP'):
                pen[k] += 1
                if t.get('animal'): an[t['animal']] += 1
            elif k == 'WEED': weed += 1
            elif t.get('crop'):
                cr[t['crop']] += 1; ncrop += 1
                if int(t.get('fertilized_until_day', -1) or -1) >= day: fert += 1
    r.update(an=dict(an), crop=dict(cr), pen=dict(pen), fert=fert, ncrop=ncrop, weed=weed, empty=empty)
    pv = ob.get('private') or {}
    r['shed'] = {k: int(v) for k, v in (pv.get('shed') or {}).items() if v}
    return r


class Acc:
    def __init__(self, seat):
        self.s = seat; self.snap = {}; self.daily = [None] * 30; self.sales = collections.defaultdict(list); self.shops = {}

    def update(self, t, ob, act):
        d, h = t // 24, t % 24
        if self.daily[d] is None:
            self.daily[d] = {'mv': 0, 'idle': 0, 'prod': 0, 'units': 0, 'hire': 0, 'ops': collections.Counter(), 'sell': collections.Counter(),
                             'buyp': collections.Counter(), 'seed': collections.Counter(), 'animal': collections.Counter(), 'land': 0}
        D = self.daily[d]
        if h == 0:
            if d in SNAP_DAYS: self.snap[d] = snapshot(ob, self.s, d)
            if d % 3 == 0: self.shops[d] = list(((ob.get('town') or {}).get('unlocked_shops')) or [])
        f = ob['farms'][self.s]; nu = 1 + len(f.get('hands') or []); D['units'] = max(D['units'], nu)
        act = act or {}
        cmds = [act.get('farmer') or ['PASS']] + list(act.get('hands') or [])
        cmds = cmds[:nu] + [['PASS']] * max(0, nu - len(cmds))
        for c in cmds:
            op = (c or ['PASS'])[0] if isinstance(c, (list, tuple)) and c else 'PASS'
            if op in MOVES: D['mv'] += 1
            elif op in (None, 'PASS'): D['idle'] += 1
            else: D['prod'] += 1; D['ops'][op] += 1
        shed = dict(((ob.get('private') or {}).get('shed')) or {}); px = (ob.get('market') or {}).get('prices') or {}
        for o in act.get('market') or []:
            if not o: continue
            k = o[0]
            try:
                if k == 'SELL':
                    it, q = o[1], int(o[2]); q2 = max(0, min(q, int(shed.get(it, 0))))
                    if q2 > 0:
                        shed[it] = int(shed.get(it, 0)) - q2; D['sell'][it] += q2
                        self.sales[it].append((t, q2, float(px.get(it, 0) or 0)))
                elif k == 'BUY_PRODUCT': D['buyp'][o[1]] += int(o[2])
                elif k == 'BUY_SEED': D['seed'][o[1]] += int(o[2])
                elif k == 'BUY_ANIMAL': D['animal'][o[1]] += int(o[2])
                elif k == 'BUY_LAND': D['land'] += 1
                elif k == 'HIRE': D['hire'] += 1
            except Exception:
                pass

    def result(self):
        daily = []
        for D in self.daily:
            if D is None: daily.append(None); continue
            daily.append({k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in D.items()})
        sales = {}
        for it, lst in self.sales.items():
            q = sum(x[1] for x in lst)
            if q <= 0: continue
            vw = sum(x[1] * x[2] for x in lst) / q
            late = sum(x[1] for x in lst if x[0] >= 27 * 24)
            ge = sum(x[1] for x in lst if x[2] >= BASE[it])
            sales[it] = {'q': q, 'vwap': round(vw, 2), 'rel': round(vw / BASE[it], 3), 'late_frac': round(late / q, 3), 'ge_base_frac': round(ge / q, 3),
                         'n_orders': len(lst), 'by_day': [sum(x[1] for x in lst if x[0] // 24 == dd) for dd in range(30)]}
        return {'snap': self.snap, 'daily': daily, 'sales': sales, 'shops': self.shops}


def from_replay(args):
    path, seats, src, meta = args
    try: J = json.load(open(path))
    except Exception: return []
    ST = J['steps']
    if len(ST) < 700: return []
    accs = {s: Acc(s) for s in seats}
    for t in range(719):
        for s in seats:
            accs[s].update(t, ST[t][s]['observation'], ST[t + 1][s].get('action') if t + 1 < len(ST) else None)
    names = (J.get('info') or {}).get('TeamNames') or ['?', '?']
    rw = [ST[-1][s].get('reward') or 0 for s in (0, 1)]
    out = []
    for s in seats:
        r = accs[s].result(); r.update(src=src[s] if isinstance(src, dict) else src, ep=str(J.get('id') or os.path.basename(path)[:-5]), seat=s,
                                       team=names[s] if s < len(names) else '?', final=rw[s], opp_final=rw[1 - s], won=int(rw[s] > rw[1 - s]), **(meta or {}))
        out.append(r)
    return out


def from_sim(args):
    idx, our, opp, seed, shops, our_seat = args
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    import kagsim

    def load(p, n):
        sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
    A = load(our, 'ours_%d' % idx); B = load(opp, 'opp_%d' % idx)
    for m in (A, B):
        try: m._state.clear()
        except Exception: pass
    mods = {our_seat: A, 1 - our_seat: B}; acc = Acc(our_seat); acc_o = Acc(1 - our_seat)
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    for t in range(719):
        acts = {}; obs = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t; obs[s] = o
            try: acts[s] = mods[s].agent(o, None)
            except Exception: acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
        acc.update(t, obs[our_seat], acts[our_seat]); acc_o.update(t, obs[1 - our_seat], acts[1 - our_seat])
        g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    out = []
    for a, src in ((acc, 'sim_ours'), (acc_o, 'sim_opp')):
        r = a.result(); r.update(src=src, ep='sim_%03d' % idx, seat=a.s, team=os.path.basename(opp)[:-3] if src == 'sim_opp' else os.path.basename(our)[:-3],
                                 final=f[a.s]['money'], opp_final=f[1 - a.s]['money'], won=int(f[a.s]['money'] > f[1 - a.s]['money']))
        out.append(r)
    return out


if __name__ == '__main__':
    mode = sys.argv[1]; jobs = []; fn = None
    if mode == 'top':
        rows = list(csv.DictReader(open(sys.argv[2])))[:int(sys.argv[3])]; out_path = sys.argv[4]; fn = from_replay
        for r in rows:
            p = '/mnt/d/kaggle/data/daily/%s.json' % r['episode_id']
            if os.path.exists(p): jobs.append((p, (0, 1), 'top', {'min_score': float(r['min_score'])}))
    elif mode == 'sub':
        out_path = sys.argv[3]; fn = from_replay
        for sub in sys.argv[2].split(','):
            rp = '/mnt/d/kaggle/data/ladder_%s/rows.json' % sub
            if not os.path.exists(rp): continue
            for r in json.load(open(rp)):
                p = '/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, r['ep'])
                if not os.path.exists(p): continue
                J = json.load(open(p)); rw = [J['steps'][-1][s].get('reward') or 0 for s in (0, 1)]; del J
                me = 0 if abs(rw[0] - r['my_reward']) < 1 else 1
                jobs.append((p, (me, 1 - me), {me: 'ladder_ours', 1 - me: 'ladder_opp'}, {'sub': sub, 'opp_score': r.get('opp_score')}))
    else:
        our = sys.argv[2]; n = int(sys.argv[3]); out_path = sys.argv[4]; fn = from_sim
        opps = os.environ['OPPS'].split(','); rng = random.Random(int(os.environ.get('GRID_SEED', '929')))
        for i in range(n):
            shops = [rng.choice(SHOPS) for _ in range(8)]
            jobs.append((i, our, opps[i % len(opps)], 5000001 + i, shops, i % 2))
    with mp.Pool(int(os.environ.get('NPROC', '6')), maxtasksperchild=2) as pool:
        with open(out_path, 'w') as fh:
            for rr in pool.imap_unordered(fn, jobs, chunksize=1):
                for x in rr: fh.write(json.dumps(x) + '\n')
    print('done', mode, len(jobs), '→', out_path)
