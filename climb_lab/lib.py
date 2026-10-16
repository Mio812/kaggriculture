# -*- coding: utf-8 -*-
"""Plan-space hill climb: shared instrument.

P0 = vN22a's own realized trajectory, extracted PER TOWN+SEAT (extract_plan_from_run.py
conventions: --basis stock, plant/herd/seeds @ next-day-h0, hands @ h23-pre).

Judging (never one opponent):
  A ourband : 4 same-band tapes  x 2 seats            (8)
  B newpool : 11 non-r5 tapes in ..._new, seat 0      (11)
  C v48     : v48_agent.py seeds 1510000..1560000 x2  (12)
  D mirror  : vs vN22a, 24 towns x 2 seats  -- VETO   (48)
Every arm is paired against tracking-P0 on the same town+seat (NOT against vN22a).
"""
import glob, json, os, statistics as st, sys, time

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/climb_lab'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
BASETAPES = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
V48_SEEDS = [1510000 + 10000 * k for k in range(6)]
MIRROR_SEEDS = [1510000 + 10000 * k for k in range(24)]

CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
SPECIES = ('COW', 'SHEEP', 'GOOSE')


def _init():
    if '/home/mio/kaggriculture/kaggriculture-cppsim' not in sys.path:
        sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
        sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')


def matches(rulers='ABCD'):
    """[(key, ruler, okind, oref, seat)] ; key is the plan filename stem."""
    out = []
    if 'A' in rulers:
        for f in sorted(glob.glob(os.path.join(OURBAND, '*.json'))):
            for s in (0, 1):
                out.append(('A_%s_s%d' % (os.path.basename(f)[:-5], s), 'A', 'tape', f, s))
    if 'B' in rulers:
        for f in sorted(glob.glob(os.path.join(NEWPOOL, '*.json'))):
            if '765581' in os.path.basename(f):
                continue
            out.append(('B_%s_s0' % os.path.basename(f)[:-5], 'B', 'tape', f, 0))
    if 'C' in rulers:
        for sd in V48_SEEDS:
            for s in (0, 1):
                out.append(('C_%d_s%d' % (sd, s), 'C', 'v48_agent.py', sd, s))
    if 'D' in rulers:
        for sd in MIRROR_SEEDS:
            for s in (0, 1):
                out.append(('D_%d_s%d' % (sd, s), 'D', 'vN22a.py', sd, s))
    if 'T' in rulers:                                   # cheap probe pool: the 12 base tapes, seat 0
        for f in sorted(glob.glob(os.path.join(BASETAPES, '*.json'))):
            out.append(('T_%s_s0' % os.path.basename(f)[:-5], 'T', 'tape', f, 0))
    return out


def _setup(okind, oref):
    if okind == 'tape':
        os.environ['TAPE_FILE'] = oref
        return int(json.load(open(oref))['seed']), 'tape_agent.py'
    os.environ.pop('TAPE_FILE', None)
    return int(oref), okind


# ---------------------------------------------------------------- extraction
def snapshot(obs, seat):
    f = obs['farms'][seat]
    priv = obs.get('private') or {}
    plant = {c: 0 for c in CROPS}
    herd = {s: 0 for s in SPECIES}
    for row in f['tiles']:
        for t in row:
            if not isinstance(t, dict):
                continue
            an = t.get('animal')
            if an in herd:
                herd[an] += 1
            elif t.get('kind') == 'PLANT' and t.get('crop') in plant:
                plant[t['crop']] += 1
    shed = priv.get('shed') or {}
    for s in SPECIES:
        herd[s] += int(shed.get(s, 0))
    for iv in (priv.get('inventories') or []):
        for s in SPECIES:
            herd[s] += int((iv or {}).get(s, 0))
    sd = priv.get('seeds') or {}
    seeds = {c: int(sd.get(c, 0)) for c in CROPS}
    return plant, herd, len(f.get('hands') or []), seeds


def extract(job):
    """job = (key, okind, oref, seat, agent) -> writes plans/P0/<key>.json, returns result dict."""
    key, okind, oref, seat, agent = job
    _init()
    import kagsim, grand_arena as GA
    seed, opp_file = _setup(okind, oref)
    os.environ['PLAN_FILE'] = ''
    a = GA.load_agent(os.path.join(DEV, agent), 'c')
    b = GA.load_agent(os.path.join(DEV, opp_file), 'o')
    g = kagsim.Game(seed)
    state, hands_of, sold, buys, lands = {}, {}, {}, {}, {}
    prev_uq = None
    for t in range(719):
        ob = g.observe(seat)
        d, h = ob['day'], ob['hour']
        uq = tuple(sorted(ob['farms'][seat].get('unlocked_quadrants') or []))
        if prev_uq is not None and uq != prev_uq:
            new = [q for q in uq if q not in prev_uq]
            if new:
                lands[d if h > 0 else d - 1] = new[0]
        prev_uq = uq
        if h == 0 and d >= 1:
            pl_, hd_, _, sd_ = snapshot(ob, seat)
            state[d - 1] = (pl_, hd_, sd_)
        if h == 23:
            hands_of[d] = snapshot(ob, seat)[2]
        if t == 718:
            pl_, hd_, hn_, sd_ = snapshot(ob, seat)
            state.setdefault(d, (pl_, hd_, sd_)); hands_of.setdefault(d, hn_)
        act = a.agent(ob)
        opp = b.agent(g.observe(1 - seat))
        for o in (act.get('market') or [])[:10]:
            if not o:
                continue
            if o[0] == 'SELL' and len(o) > 2 and int(o[2]) > 0:
                sold.setdefault((d, h), {})
                sold[(d, h)][o[1]] = sold[(d, h)].get(o[1], 0) + int(o[2])
            elif o[0] == 'BUY_PRODUCT' and len(o) > 2 and int(o[2]) > 0:
                buys.setdefault(d, {})
                buys[d][o[1]] = buys[d].get(o[1], 0) + int(o[2])
        g.step(act, opp) if seat == 0 else g.step(opp, act)
    fin = g.observe(seat)
    days = []
    for d in range(30):
        sell, cap = {}, {}
        for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT', 'CARROT'):
            hs = [h for h in range(24) if sold.get((d, h), {}).get(it, 0) > 0]
            if hs:
                tot = sum(sold[(d, h)][it] for h in hs)
                sell[it] = [[hs[0], hs[-1], int(tot)]]
                cap[it] = int(tot)
        plant, herd, sds = state.get(d, ({c: 0 for c in CROPS}, {s: 0 for s in SPECIES}, {c: 0 for c in CROPS}))
        days.append({'day': d, 'sell': sell, 'sell_cap': cap,
                     'plant': {c: plant[c] + sds.get(c, 0) for c in CROPS},     # --basis stock
                     'plant_tiles': dict(plant), 'plant_seeds': dict(sds),
                     'herd': herd, 'hands': hands_of.get(d, 0),
                     'buy': {k: int(v) for k, v in sorted(buys.get(d, {}).items()) if v},
                     'land': lands.get(d)})
    plan = {'schema': 'mpc_plan_v1',
            'meta': {'source': 'self-run P0', 'agent': agent, 'key': key, 'seed': seed, 'player': seat,
                     'granularity': 'day', 'basis': 'issued', 'plant_basis': 'stock',
                     'snapshot_at': 'plant/herd/seeds@next-day-h0, hands@h23-pre',
                     'final_money': fin['farms'][seat]['money'], 'opp_money': fin['farms'][1 - seat]['money']},
            'days': days}
    out = os.path.join(LAB, 'plans', 'P0', key + '.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(plan, open(out, 'w'), indent=1)
    return dict(key=key, me=fin['farms'][seat]['money'], op=fin['farms'][1 - seat]['money'])


# ---------------------------------------------------------------- play
def play(job):
    """job = (key, agent, planfile, okind, oref, seat, knobs, want_dev)"""
    key, agent, planfile, okind, oref, seat, knobs, want_dev = job
    _init()
    import kagsim, grand_arena as GA
    seed, opp_file = _setup(okind, oref)
    os.environ['PLAN_FILE'] = planfile or ''
    a = GA.load_agent(os.path.join(DEV, agent), 'c')
    try:
        a._P['plan_file'] = planfile or ''
        if planfile and knobs:
            a._P.update(knobs)
    except Exception:
        pass
    b = GA.load_agent(os.path.join(DEV, opp_file), 'o')
    g = kagsim.Game(seed)
    t0 = time.time()
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(a.agent(o0), b.agent(o1))
        else:
            g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']
    dev = list(getattr(a, '_PLANDEV', {}).get('rows', [])) if want_dev else []
    return dict(key=key, me=f[seat]['money'], op=f[1 - seat]['money'],
                diff=f[seat]['money'] - f[1 - seat]['money'], dev=dev, secs=time.time() - t0)


def run(keys_jobs, procs=6):
    from multiprocessing import Pool
    with Pool(procs) as p:
        return p.map(play, keys_jobs)


# ---------------------------------------------------------------- plan edits
def load_plan(setname, key):
    return json.load(open(os.path.join(LAB, 'plans', setname, key + '.json')))


def save_plan(setname, key, plan):
    d = os.path.join(LAB, 'plans', setname)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, key + '.json')
    json.dump(plan, open(p, 'w'), indent=1)
    return p


def plan_path(setname, key):
    return os.path.join(LAB, 'plans', setname, key + '.json')


def perturb(plan, spec):
    """spec = dict(kind=..., ...). Returns a NEW plan dict (P0 untouched)."""
    import copy
    p = copy.deepcopy(plan)
    k = spec['kind']
    if k == 'crop':
        c, dv, d0, d1 = spec['crop'], spec['delta'], spec.get('d0', 0), spec.get('d1', 29)
        for e in p['days']:
            if d0 <= e['day'] <= d1:
                e['plant'][c] = max(0, int(e['plant'].get(c, 0)) + dv)
    elif k == 'herd':
        sp, dv, d0, d1 = spec['sp'], spec['delta'], spec.get('d0', 0), spec.get('d1', 29)
        for e in p['days']:
            if d0 <= e['day'] <= d1:
                e['herd'][sp] = max(0, int(e['herd'].get(sp, 0)) + dv)
    elif k == 'hands':
        dv, d0, d1, cap = spec['delta'], spec.get('d0', 0), spec.get('d1', 29), spec.get('cap', 12)
        for e in p['days']:
            if d0 <= e['day'] <= d1 and e.get('hands') is not None:
                e['hands'] = max(0, min(cap, int(e['hands']) + dv))
    elif k == 'land_early':
        # move every land purchase `n` days earlier (order preserved, no collisions)
        n = spec.get('n', 1)
        got = [(e['day'], e['land']) for e in p['days'] if e.get('land')]
        for e in p['days']:
            e['land'] = None
        used = set()
        for d, q in got:
            nd = max(0, d - n)
            while nd in used:
                nd += 1
            used.add(nd)
            p['days'][nd]['land'] = q
    else:
        raise ValueError(k)
    return p


# ---------------------------------------------------------------- stats
def paired(cand, base):
    """cand/base = {key: result}. Returns per-ruler stats."""
    out = {}
    for R in 'ABCDT':
        ks = [k for k in base if k.startswith(R + '_') and k in cand]
        if not ks:
            continue
        d = [cand[k]['diff'] - base[k]['diff'] for k in ks]
        dme = [cand[k]['me'] - base[k]['me'] for k in ks]
        dop = [cand[k]['op'] - base[k]['op'] for k in ks]
        se = (st.stdev(d) / len(d) ** 0.5) if len(d) > 1 else 0.0
        out[R] = dict(n=len(ks), delta=st.mean(d), se=se, pos=sum(1 for x in d if x > 0),
                      d_me=st.mean(dme), d_op=st.mean(dop),
                      base_me=st.mean(base[k]['me'] for k in ks), base_op=st.mean(base[k]['op'] for k in ks),
                      cnd_me=st.mean(cand[k]['me'] for k in ks), cnd_op=st.mean(cand[k]['op'] for k in ks),
                      base_win=sum(1 for k in ks if base[k]['diff'] > 0),
                      cnd_win=sum(1 for k in ks if cand[k]['diff'] > 0))
    return out


def fmt(name, stats, order='ABCD'):
    lines = ['%s' % name]
    for R in order:
        if R not in stats:
            continue
        o = stats[R]
        lines.append('   %s n=%-3d  d(diff) %+8.0f +- %6.0f  pos %2d/%-2d | d(our) %+8.0f d(opp) %+8.0f'
                     ' | base %7.0f|%-7.0f cand %7.0f|%-7.0f  win %d->%d'
                     % (R, o['n'], o['delta'], o['se'], o['pos'], o['n'], o['d_me'], o['d_op'],
                        o['base_me'], o['base_op'], o['cnd_me'], o['cnd_op'], o['base_win'], o['cnd_win']))
    return '\n'.join(lines)


def fidelity_rows(devs):
    """devs = list of _PLANDEV row-lists. Returns signed mean (plan - achieved) per field."""
    acc = {}
    for rows in devs:
        for r in rows:
            if 'plant_plan' in r:
                for c in CROPS:
                    acc.setdefault('plant ' + c[:5], []).append(r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0))
                    acc.setdefault('+seed ' + c[:5], []).append(
                        r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0) - r['seeds'].get(c, 0))
                for s in SPECIES:
                    acc.setdefault('herd ' + s[:5], []).append(r['herd_plan'].get(s, 0) - r['herd_got'].get(s, 0))
            if r.get('hands_plan') is not None:
                acc.setdefault('hands', []).append(r['hands_plan'] - r['hands_got'])
    return {k: (st.mean(v), st.mean(abs(x) for x in v), max(v, key=abs)) for k, v in acc.items()}
