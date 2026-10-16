"""Record BOTH players' per-hour sales in real tape games, so the intra-day market model
can be validated against actual revenue."""
import sys, os, json, glob, pickle
from collections import Counter
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim, grand_arena as GA
import mkt

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'MELON': 80, 'STRAWBERRY': 100}
ANIMAL_COST = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}


def sells_from_orders(orders, shed, inv, money, cap=100):
    """Exact per-item sell/buy quantities for one player's market phase (engine order)."""
    sold, bought = Counter(), Counter()
    for o in (orders or [])[:10]:
        if not isinstance(o, list) or not o or o[0] in ('HIRE', 'BUY_LAND'):
            continue
        if len(o) < 3:
            continue
        try:
            n = int(o[2])
        except Exception:
            continue
        if n <= 0:
            continue
        op, item = o[0], o[1]
        for _ in range(n):
            if op == 'SELL':
                if item not in mkt.ITEMS or shed.get(item, 0) <= 0:
                    break
                p = mkt.price(item, inv[item])
                shed[item] -= 1
                sold[item] += 1
                if p > 1:
                    inv[item] += 1
            elif op == 'BUY_PRODUCT':
                if item not in ('WHEAT', 'FERTILIZER'):
                    break
                p = mkt.price(item, inv[item] - 1)
                if money < p or sum(shed.values()) >= cap:
                    break
                money -= p
                shed[item] = shed.get(item, 0) + 1
                inv[item] -= 1
                bought[item] += 1
            elif op == 'BUY_SEED':
                if item not in SEED_COST or money < SEED_COST[item]:
                    break
                money -= SEED_COST[item]
            elif op == 'BUY_ANIMAL':
                if item not in ANIMAL_COST or money < ANIMAL_COST[item] or \
                        sum(shed.values()) >= cap:
                    break
                money -= ANIMAL_COST[item]
                shed[item] = shed.get(item, 0) + 1
            else:
                break
    return sold, bought


SHED_TILES = {(4, 4), (5, 4), (4, 5), (5, 5)}


def post_action_shed(obs, act, pid, cap=100):
    """Shed contents AFTER this step's unit actions but BEFORE the market phase.
    Unit actions run first inside a step (interpreter L916-939), so an agent can DROP or
    PLACE a backpack into the shed and SELL it in the same turn."""
    shed = dict(obs['private']['shed'])
    invs = [dict(x) for x in obs['private']['inventories']]
    farm = obs['farms'][pid]
    pos = [tuple(farm['farmer'])] + [tuple(q) for q in farm['hands']]
    ops = [act.get('farmer')] + list(act.get('hands') or [])
    for i in range(len(pos)):
        o = ops[i] if i < len(ops) and ops[i] else ['PASS']
        if not isinstance(o, list) or not o:
            continue
        op = o[0]
        if op not in ('DROP', 'PICKUP', 'PLACE') or pos[i] not in SHED_TILES:
            continue
        inv = invs[i] if i < len(invs) else {}
        if op == 'DROP':
            for it, n in list(inv.items()):
                if n <= 0:
                    continue
                room = max(0, cap - sum(shed.values()))
                take = min(n, room)
                if take:
                    shed[it] = shed.get(it, 0) + take
                inv[it] = 0
        elif op == 'PICKUP' and len(o) >= 2:
            it = o[1]
            n = int(o[2]) if len(o) >= 3 else 1
            n = min(n, shed.get(it, 0))
            if n > 0:
                shed[it] -= n
                inv[it] = inv.get(it, 0) + n
        elif op == 'PLACE' and len(o) >= 2:
            it = o[1]
            if it in ANIMAL_COST:
                continue
            n = int(o[2]) if len(o) >= 3 else 1
            n = min(n, inv.get(it, 0), max(0, cap - sum(shed.values())))
            if n > 0:
                inv[it] -= n
                shed[it] = shed.get(it, 0) + n
    return shed


def run(me_path, tape, label):
    os.environ['TAPE_FILE'] = tape
    seed = json.load(open(tape))['seed']
    A = GA.load_agent(me_path, 'c')
    B = GA.load_agent(f'{DEV}/tape_agent.py', 'o')
    g = kagsim.Game(seed)
    # sells[p][item][step]
    S = [{it: [0] * 720 for it in mkt.ITEMS} for _ in range(2)]
    shops_by_day = [None]*30
    inv0 = None
    Bq = [{it: [0] * 720 for it in mkt.ITEMS} for _ in range(2)]
    for t in range(719):
        o0 = g.observe(0); o1 = g.observe(1)
        a0 = A.agent(o0) or {}
        a1 = B.agent(o1) or {}
        # the engine quotes both players against the SAME pre-commit inventory per unit,
        # committing player 0 then player 1; approximate with sequential 0 then 1
        inv = dict(o0['market']['inventory'])
        if inv0 is None: inv0 = dict(inv)
        if o0['hour'] == 0: shops_by_day[o0['day']] = list(o0['town']['unlocked_shops'])
        for pid, (obs, act) in enumerate(((o0, a0), (o1, a1))):
            shed = post_action_shed(obs, act, pid)
            s, b = sells_from_orders(act.get('market'), shed, inv,
                                     obs['farms'][pid]['money'])
            for it, n in s.items():
                S[pid][it][t] = n
            for it, n in b.items():
                Bq[pid][it][t] = n
        g.step(a0, a1)
    te0 = g.telemetry(0); te1 = g.telemetry(1)
    f = g.observe(0)['farms']
    return dict(label=label, tape=os.path.basename(tape), seed=seed,
                sells=S, buys=Bq, te=[te0, te1], shops=shops_by_day, inv0=inv0,
                money=[f[0]['money'], f[1]['money']])


if __name__ == '__main__':
    out = []
    for tp in TAPES:
        R = run(f'{DEV}/vN22a.py', tp, 'vN22a')
        out.append(R)
        tot0 = {it: sum(R['sells'][0][it]) for it in mkt.ITEMS if sum(R['sells'][0][it])}
        print(f"{R['tape'][:20]} seed {R['seed']:>11d}  us ${R['money'][0]:9,.0f} "
              f"opp ${R['money'][1]:9,.0f} | our sold {sum(tot0.values()):5d} "
              f"vs telemetry {R['te'][0]['sold_units']:5d}  "
              f"opp sold {sum(sum(R['sells'][1][it]) for it in mkt.ITEMS):5d} "
              f"vs {R['te'][1]['sold_units']:5d}")
    pickle.dump(out, open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'wb'))
    print('saved hourly.pkl')
