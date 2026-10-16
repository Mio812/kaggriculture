# TASK B: per-tile crop lifecycle tracer. Runs <agent> vs a tape at seat 0 and reports, per crop:
#   plantings, mean lifetime(h), mean yield/planting, replant lag(h), watered-day rate, fertilize rate,
#   mature-unharvested tile-hours, plus farm-level idle tile-hours and the unit action mix (walk vs act).
import os, sys, json, glob, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
DEV = '/home/mio/kaggriculture/dev'
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
FIRST = {'WHEAT': 2, 'MELON': 10, 'STRAWBERRY': 10, 'TOMATO': 8, 'CARROT': 2}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}


def run(agent_file, tape, knobs_json='{}'):
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, agent_file), 'c')
    _k = json.loads(knobs_json)
    if _k: a._P.update(_k)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    prev = {}
    S = collections.defaultdict(lambda: collections.defaultdict(float))   # crop -> stat -> value
    acts = collections.Counter()
    idle_h = 0; empty_since = {}
    replant_lag = collections.defaultdict(list)
    carried_h=0; drops=[]; seedwait={'have':0,'none':0}; walkrun=[]
    live = {}          # tile -> dict(crop, plant_step, yield_taken, watered_days, alive_days, fert_n, mature_h)
    last_free = {}     # tile -> step it became empty
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]; tiles = me['tiles']
        uq = me.get('unlocked_quadrants', ['NW'])
        zones = [(0, 0)] + ([(5, 0)] if 'NE' in uq else []) + ([(0, 5)] if 'SW' in uq else []) + ([(5, 5)] if 'SE' in uq else [])
        for zx, zy in zones:
            for dy in range(5):
                for dx in range(5):
                    x, y = zx + dx, zy + dy
                    if (x, y) in SHED: continue
                    cur = tiles[y][x]
                    pv = prev.get((x, y), 'INIT')
                    ck = isinstance(cur, dict) and cur.get('kind') == 'PLANT'
                    pk = isinstance(pv, dict) and pv.get('kind') == 'PLANT'
                    if cur is None:
                        idle_h += 1
                        if (x, y) not in last_free: last_free[(x, y)] = t
                    if ck:
                        cr = cur['crop']; yu = cur.get('yield_units', 0); age = d - cur.get('planted_day', d)
                        if not pk:                                   # newly planted
                            if (x, y) in last_free and pv != 'INIT': replant_lag[cr].append(t - last_free[(x, y)])
                            last_free.pop((x, y), None)
                            live[(x, y)] = {'crop': cr, 'p': t, 'y': 0, 'w': set(), 'f': 0, 'mh': 0}
                            S[cr]['n'] += 1
                        L = live.get((x, y))
                        if L is not None:
                            if yu > 0 and age >= FIRST.get(cr, 99): L['mh'] += 1
                            if cur.get('watered_today'): L['w'].add(d)
                            if pk and cur.get('fertilized_until_day', -1) > pv.get('fertilized_until_day', -1): L['f'] += 1
                            if pk and yu < pv.get('yield_units', 0): L['y'] += pv['yield_units'] - yu
                    elif pk:                                          # plant left the tile
                        L = live.pop((x, y), None)
                        if L is not None:
                            cr = L['crop']
                            if cur is None: L['y'] += pv.get('yield_units', 0)   # one-shot HARVEST clears the tile
                            S[cr]['life'] += t - L['p']; S[cr]['yield'] += L['y']; S[cr]['wd'] += len(L['w'])
                            S[cr]['ad'] += max(1, (t - L['p']) / 24.0); S[cr]['fert'] += L['f']; S[cr]['mh'] += L['mh']
                            S[cr]['done'] += 1
                            if isinstance(cur, dict) and cur.get('kind') == 'WEED': S[cr]['weed'] += 1
                        last_free[(x, y)] = t
                    prev[(x, y)] = cur
        _inv=o['private'].get('inventories') or [{}]
        _SELLABLE=('MILK','WOOL','EGG','STRAWBERRY','MELON','TOMATO')
        carried_h += sum(iv.get(k,0) for iv in _inv for k in _SELLABLE)
        _free=sum(1 for zx,zy in zones for dy in range(5) for dx in range(5) if (zx+dx,zy+dy) not in SHED and tiles[zy+dy][zx+dx] is None)
        _sd=(o['private'].get('seeds') or {}); _sn=sum(_sd.values())
        if _free>0: seedwait['have' if _sn>0 else 'none'] += 1
        act = a.agent(o)
        for u in [act.get('farmer')] + list(act.get('hands') or []):
            if not u: acts['NONE'] += 1
            elif u[0] in MOVES: acts['WALK'] += 1
            else:
                acts[u[0]] += 1
                if u[0]=='DROP': drops.append(sum(iv.get(k,0) for k in _SELLABLE for iv in [_inv[0]]))
        g.step(act, b.agent(g.observe(1)))
    for (x, y), L in live.items():                                    # still standing at the end
        cr = L['crop']; S[cr]['life'] += 719 - L['p']; S[cr]['yield'] += L['y']; S[cr]['wd'] += len(L['w'])
        S[cr]['ad'] += max(1, (719 - L['p']) / 24.0); S[cr]['fert'] += L['f']; S[cr]['mh'] += L['mh']; S[cr]['done'] += 1
    tl = g.telemetry(0)
    return {'S': {k: dict(v) for k, v in S.items()}, 'acts': dict(acts), 'idle_h': idle_h,
            'lag': {k: (sum(v) / len(v), len(v)) for k, v in replant_lag.items() if v},
            'carried_h': carried_h, 'ndrop': len(drops), 'sw': dict(seedwait), 'prod': tl['produced_by_item'], 'money': g.observe(0)['farms'][0]['money'], 'sold': tl['sold_by_item']}


if __name__ == '__main__':
    import multiprocessing as mp
    TAPES = [t for t in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
             if '105472346' in t or '105480369' in t]
    # (标签, 文件, 旋钮 json)
    _C = os.environ.get('AB_ME', 'vN30a.py')
    AG = [('vN22a', 'vN22a.py', '{}')] + [(a_.split('|')[0], _C, a_.split('|')[1]) for a_ in sys.argv[1:]]
    jobs = [(f, tp, k) for _, f, k in AG for tp in TAPES]
    with mp.Pool(4) as pool: out = pool.starmap(run, jobs)
    R = {}
    for (lb, f, k), i0 in zip(AG, range(0, len(jobs), len(TAPES))): R[lb] = out[i0:i0 + len(TAPES)]
    for ag, _f, _k in AG:
        rs = R[ag]
        print('===== %s %s money=%s produced=%s sold=%s' % (ag, _k, [round(r['money']) for r in rs],
              {k: round(sum(r['prod'].get(k, 0) for r in rs) / len(rs)) for k in ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO')},
              {k: round(sum(r['sold'].get(k, 0) for r in rs) / len(rs)) for k in ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO', 'FERTILIZER')}))
        print('  %-11s %5s %7s %8s %8s %7s %7s %8s %8s' % ('crop', 'n', 'life_h', 'yld/pl', 'wat/day', 'fert/pl', 'weed', 'mature_h', 'replant_h'))
        for cr in ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO'):
            v = [r['S'].get(cr) for r in rs if r['S'].get(cr)]
            if not v: continue
            f = lambda k: sum(x.get(k, 0) for x in v) / len(v)
            n = max(1e-9, f('done'))
            lag = [r['lag'].get(cr) for r in rs if r['lag'].get(cr)]
            print('  %-11s %5.0f %7.1f %8.2f %8.2f %7.2f %7.0f %8.1f %8.1f' % (
                cr, n, f('life') / n, f('yield') / n, f('wd') / max(1e-9, f('ad')), f('fert') / n, f('weed'),
                f('mh') / n, (sum(l[0] * l[1] for l in lag) / max(1, sum(l[1] for l in lag))) if lag else -1))
        ac = {}
        for r in rs:
            for k, q in r['acts'].items(): ac[k] = ac.get(k, 0) + q / len(rs)
        tot = sum(ac.values())
        print('  LATENCY: idle tile-h %.0f | goods-held unit-h %.0f | DROP acts %.0f | empty-tile-h with seeds %.0f / without %.0f' % (
              sum(r['idle_h'] for r in rs)/len(rs), sum(r['carried_h'] for r in rs)/len(rs), sum(r['ndrop'] for r in rs)/len(rs),
              sum(r['sw'].get('have',0) for r in rs)/len(rs), sum(r['sw'].get('none',0) for r in rs)/len(rs)))
        print('  actions %d: %s' % (tot,
              ' '.join('%s %.0f%%' % (k, 100 * q / tot) for k, q in sorted(ac.items(), key=lambda kv: -kv[1]))))
