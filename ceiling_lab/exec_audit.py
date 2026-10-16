"""Feasibility audit: take a REAL executed action stream and evaluate it against the LP's
constraint set and objective, at daily resolution.

For each game we record, per day: hands, plots by crop, animals by type, unit-hours by
action kind (incl. moves), units produced / sold / bought by item, revenue, money, shed
occupancy, market orders per turn.  Then we ask the LP's questions of it.
"""
import sys, os, json, glob, math
from collections import Counter, defaultdict
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim, grand_arena as GA
import mkt, lines as LN

DEV = '/home/mio/kaggriculture/dev'
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
WORK = {'WATER', 'PLANT', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER',
        'DIG', 'BUILD_COOP', 'BUILD_PASTURE'}
LOGI_OPS = {'PICKUP', 'DROP', 'PLACE'}
SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'MELON': 80, 'STRAWBERRY': 100}
ANIMAL_COST = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}
LAND_PRICES = [1000, 2000, 4000]


def replay_market(orders, shed, money, inv, hires_today, n_land, cap=100):
    """Engine-faithful single-player market phase (verified against the engine in
    verify_market.py).  Returns (sold{}, bought{}, revenue, spend, n_hires, n_land_new)."""
    sold, bought = Counter(), Counter()
    rev = spend = 0.0
    nh = 0
    q = [o for o in (orders or [])][:10]
    for o in q:
        if not isinstance(o, list) or not o:
            continue
        op = o[0]
        if op == 'HIRE':
            c = LN.fib(hires_today)
            if money >= c:
                money -= c; spend += c; hires_today += 1; nh += 1
            continue
        if op == 'BUY_LAND':
            if n_land < 3 and money >= LAND_PRICES[n_land]:
                money -= LAND_PRICES[n_land]; spend += LAND_PRICES[n_land]; n_land += 1
            continue
        if len(o) < 3:
            continue
        try:
            n = int(o[2])
        except Exception:
            continue
        if n <= 0:
            continue
        item = o[1]
        for _ in range(n):
            if op == 'SELL':
                if item not in mkt.ITEMS or shed.get(item, 0) <= 0:
                    break
                p = mkt.price(item, inv[item])
                shed[item] -= 1; money += p; rev += p; sold[item] += 1
                if p > 1:
                    inv[item] += 1
            elif op == 'BUY_PRODUCT':
                if item not in ('WHEAT', 'FERTILIZER'):
                    break
                p = mkt.price(item, inv[item] - 1)
                if money < p or sum(shed.values()) >= cap:
                    break
                money -= p; spend += p; shed[item] = shed.get(item, 0) + 1
                inv[item] -= 1; bought[item] += 1
            elif op == 'BUY_SEED':
                if item not in SEED_COST or money < SEED_COST[item]:
                    break
                money -= SEED_COST[item]; spend += SEED_COST[item]
            elif op == 'BUY_ANIMAL':
                if item not in ANIMAL_COST or money < ANIMAL_COST[item] or \
                        sum(shed.values()) >= cap:
                    break
                money -= ANIMAL_COST[item]; spend += ANIMAL_COST[item]
                shed[item] = shed.get(item, 0) + 1; bought[item] += 1
            else:
                break
    return sold, bought, rev, spend, nh, n_land, money


def tile_census(farm):
    c = Counter()
    for row in farm['tiles']:
        for t in row:
            if t is None:
                c['EMPTY'] += 1
            elif t == 'LOCKED':
                c['LOCKED'] += 1
            elif isinstance(t, dict):
                k = t.get('kind')
                if 'animal' in t:
                    c['A_' + t['animal']] += 1
                elif k == 'PLANT':
                    c['C_' + t['crop']] += 1
                elif k == 'WEED':
                    c['WEED'] += 1
                else:
                    c['STRUCT_' + str(k)] += 1
    return c


def audit(agent_path, seed, opp_path=None, tape=None, label=''):
    if tape:
        os.environ['TAPE_FILE'] = tape
        seed = json.load(open(tape))['seed']
    A = GA.load_agent(agent_path, 'c')
    B = GA.load_agent(opp_path, 'o') if opp_path else None
    g = kagsim.Game(seed)
    PASSA = {'farmer': ['PASS'], 'hands': [], 'market': []}

    days = [defaultdict(float) for _ in range(30)]
    ops_day = [Counter() for _ in range(30)]
    tiles_day = [None] * 30
    sold_day = [Counter() for _ in range(30)]
    bought_day = [Counter() for _ in range(30)]
    plant_day = [Counter() for _ in range(30)]
    place_day = [Counter() for _ in range(30)]
    shed_peak = 0
    max_orders = 0
    min_money = 1e18
    money_day = [0.0] * 30
    cash_day0 = [0.0] * 30
    inv_track = None

    for t in range(719):
        ob = g.observe(0)
        d, h = ob['day'], ob['hour']
        farm = ob['farms'][0]
        priv = ob['private']
        if h == 0:
            tiles_day[d] = tile_census(farm)
            cash_day0[d] = farm['money']
        act = A.agent(ob) or {}
        oppact = B.agent(g.observe(1)) if B else PASSA
        units = [act.get('farmer')] + list(act.get('hands') or [])
        n_units = 1 + len(farm['hands'])
        days[d]['unit_hours_avail'] += n_units
        for i in range(n_units):
            o = units[i] if i < len(units) and units[i] else ['PASS']
            k = o[0] if isinstance(o, list) and o else 'PASS'
            k = 'MOVE' if k in MOVES else k
            ops_day[d][k] += 1
            if k == 'PLANT' and len(o) > 1:
                plant_day[d][o[1]] += 1
            if k == 'PLACE' and len(o) > 1 and o[1] in ANIMAL_COST:
                place_day[d][o[1]] += 1
        mo = act.get('market') or []
        max_orders = max(max_orders, len(mo))
        # replay our own market phase for an exact per-item ledger
        shed = dict(priv['shed'])
        inv = dict(ob['market']['inventory'])
        s, b, rev, spend, nh, _, _ = replay_market(
            mo, shed, farm['money'], inv, farm['hires_today'],
            len(farm['unlocked_quadrants']) - 1)
        sold_day[d].update(s); bought_day[d].update(b)
        days[d]['revenue'] += rev; days[d]['spend'] += spend; days[d]['hires'] += nh
        shed_peak = max(shed_peak, sum(priv['shed'].values()))
        min_money = min(min_money, farm['money'])
        g.step(act, oppact)
        if h == 23 or t == 718:
            money_day[d] = g.observe(0)['farms'][0]['money']

    te = g.telemetry(0)
    fin = g.observe(0)
    return dict(label=label or os.path.basename(agent_path), seed=seed, tape=tape,
                money=fin['farms'][0]['money'], opp_money=fin['farms'][1]['money'],
                te=te, days=days, ops=ops_day, tiles=tiles_day, sold=sold_day,
                bought=bought_day, plants=plant_day, places=place_day,
                shed_peak=shed_peak, max_orders=max_orders, min_money=min_money,
                money_day=money_day, cash_day0=cash_day0)


def summarise(R):
    te = R['te']
    print(f"\n{'='*100}\n{R['label']}  seed={R['seed']}  "
          f"{'tape='+os.path.basename(R['tape']) if R['tape'] else 'vs PASS'}")
    print(f"  money ${R['money']:,.0f}  opp ${R['opp_money']:,.0f}  "
          f"revenue ${te['sell_revenue']:,.0f}  spend ${te['total_spend']:,.0f}  "
          f"hire_paid ${te['hire_paid']:,}")
    print(f"  sold {te['sold_units']} units @ ${te['sell_revenue']/max(te['sold_units'],1):.1f}"
          f"   of which at the $1 floor: {te['sell_dead_units']} "
          f"({100*te['sell_dead_units']/max(te['sold_units'],1):.0f}%)")
    print(f"  shed peak {R['shed_peak']}/100, discarded {te['shed_discarded_units']} units,"
          f" min cash ${R['min_money']:,.0f}, max market orders/turn {R['max_orders']}/10")
    tot = Counter()
    for c in R['ops']:
        tot.update(c)
    n_avail = sum(d['unit_hours_avail'] for d in R['days'])
    work = sum(tot[k] for k in WORK)
    logi = sum(tot[k] for k in LOGI_OPS)
    print(f"  unit-hours: available {n_avail:.0f} | MOVE {tot['MOVE']} "
          f"({100*tot['MOVE']/n_avail:.0f}%) | work {work} ({100*work/n_avail:.0f}%) | "
          f"pickup/drop/place {logi} ({100*logi/n_avail:.0f}%) | PASS {tot['PASS']} "
          f"({100*tot['PASS']/n_avail:.0f}%)")
    print('  by op: ' + ' '.join(f"{k}={v}" for k, v in tot.most_common()))
    print('  produced: ' + ' '.join(f"{k[:4]}={v}" for k, v in te['produced_by_item'].items() if v))
    print('  sold    : ' + ' '.join(f"{k[:4]}={v}" for k, v in te['sold_by_item'].items() if v))
    return tot, n_avail


if __name__ == '__main__':
    TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
    runs = []
    for lab, path in (('r5', f'{DEV}/f1r5/main.py'), ('vN22a', f'{DEV}/vN22a.py')):
        R = audit(path, 300001, label=f'{lab} solo')
        summarise(R); runs.append(R)
        if TAPES:
            R2 = audit(path, None, opp_path=f'{DEV}/tape_agent.py', tape=TAPES[0],
                       label=f'{lab} vs tape')
            summarise(R2); runs.append(R2)
    import pickle
    pickle.dump(runs, open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'wb'))
    print('\nsaved audit_runs.pkl')
