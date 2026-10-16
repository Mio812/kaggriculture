"""Spatial feasibility: measure how a real stream's daily MOVE total is generated.

Per unit per day we reconstruct the walk: spawn -> work tile -> work tile -> ... and count
  visits      = maximal blocks of consecutive work actions on one tile
  moves       = NORTH/SOUTH/EAST/WEST actions
  shed trips  = PICKUP/DROP/PLACE performed on a shed-access tile
so that   moves = outbound + inter-visit travel + shed round trips.
"""
import sys, os, json, glob, pickle
from collections import Counter, defaultdict
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
WORK = {'WATER', 'PLANT', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE',
        'COLLECT_FERTILIZER', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE'}
SHEDOPS = {'PICKUP', 'DROP', 'PLACE'}
SHED_TILES = {(4, 4), (5, 4), (4, 5), (5, 5)}
ANIMAL_TASKS = {'FEED', 'CARE', 'COLLECT_FERTILIZER'}
CROP_TASKS = {'WATER', 'PLANT', 'FERTILIZE', 'DIG'}


def man(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def trace(agent_path, seed, label):
    A = GA.load_agent(agent_path, 'c')
    g = kagsim.Game(seed)
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    # per (day, unit) -> list of (pos, op)
    tape = defaultdict(list)
    day_state = {}
    for t in range(719):
        ob = g.observe(0)
        d, h = ob['day'], ob['hour']
        farm = ob['farms'][0]
        if h == 0:
            tiles = farm['tiles']
            act_tiles = sum(1 for row in tiles for x in row
                            if isinstance(x, dict) and x.get('kind') in
                            ('PLANT',) or (isinstance(x, dict) and 'animal' in x))
            herd = sum(1 for row in tiles for x in row
                       if isinstance(x, dict) and 'animal' in x)
            plants = sum(1 for row in tiles for x in row
                         if isinstance(x, dict) and x.get('kind') == 'PLANT')
            day_state[d] = dict(active=plants + herd, plants=plants, herd=herd)
        act = A.agent(ob) or {}
        units = [act.get('farmer')] + list(act.get('hands') or [])
        pos = [tuple(farm['farmer'])] + [tuple(p) for p in farm['hands']]
        for i in range(len(pos)):
            o = units[i] if i < len(units) and units[i] else ['PASS']
            op = o[0] if isinstance(o, list) and o else 'PASS'
            tape[(d, i)].append((pos[i], op))
        g.step(act, PASS)

    rows = []
    for d in range(30):
        tot = Counter()
        visits = 0
        vis_by_task = Counter()
        moves_between = 0
        outbound = 0
        shedtrips = 0
        tiles_worked = set()
        units = 0
        dist_sum = 0
        for i in range(40):
            seq = tape.get((d, i))
            if not seq:
                continue
            units += 1
            last_work_tile = None
            first_work = None
            prev_pos = seq[0][0]
            for pos, op in seq:
                if op in MOVES:
                    tot['MOVE'] += 1
                elif op in WORK:
                    tot[op] += 1
                    tiles_worked.add(pos)
                    if pos != last_work_tile:
                        visits += 1
                        kind = ('animal' if op in ANIMAL_TASKS else
                                'crop' if op in CROP_TASKS else 'harvest')
                        vis_by_task[kind] += 1
                        if first_work is None:
                            first_work = pos
                            outbound += man(seq[0][0], pos)
                        else:
                            moves_between += man(last_work_tile, pos)
                        last_work_tile = pos
                elif op in SHEDOPS:
                    tot[op] += 1
                    if pos in SHED_TILES:
                        shedtrips += 1
                        if last_work_tile is not None:
                            moves_between += man(last_work_tile, pos)
                            last_work_tile = pos
                else:
                    tot['PASS'] += 1
            if first_work is not None:
                dist_sum += man((4, 4), first_work)
        st = day_state.get(d, dict(active=0, plants=0, herd=0))
        rows.append(dict(day=d, units=units, moves=tot['MOVE'], visits=visits,
                         work=sum(tot[k] for k in WORK), shedops=sum(tot[k] for k in SHEDOPS),
                         shedtrips=shedtrips, tiles=len(tiles_worked),
                         outbound=outbound, between=moves_between,
                         dist=dist_sum / max(units, 1), **st,
                         vis_crop=vis_by_task['crop'], vis_animal=vis_by_task['animal'],
                         vis_harvest=vis_by_task['harvest'], pass_=tot['PASS']))
    return dict(label=label, rows=rows)


if __name__ == '__main__':
    out = []
    for lab, path in (('r5', f'{DEV}/f1r5/main.py'), ('vN22a', f'{DEV}/vN22a.py')):
        R = trace(path, 300001, lab)
        out.append(R)
        rs = R['rows']
        print(f"\n{'='*112}\n{lab} solo, seed 300001")
        print(f"{'d':>3s} {'un':>3s} {'plants':>6s} {'herd':>4s} {'tiles':>5s} {'visits':>6s} "
              f"{'moves':>5s} {'m/visit':>7s} {'outb':>5s} {'betw':>5s} {'shedT':>5s} "
              f"{'work':>5s} {'PASS':>5s} {'dist':>5s}")
        for r in rs:
            if r['day'] % 3 and r['day'] not in (1, 29):
                continue
            print(f"{r['day']:3d} {r['units']:3d} {r['plants']:6d} {r['herd']:4d} "
                  f"{r['tiles']:5d} {r['visits']:6d} {r['moves']:5d} "
                  f"{r['moves']/max(r['visits'],1):7.2f} {r['outbound']:5d} {r['between']:5d} "
                  f"{r['shedtrips']:5d} {r['work']:5d} {r['pass_']:5d} {r['dist']:5.1f}")
        M = sum(r['moves'] for r in rs); V = sum(r['visits'] for r in rs)
        O = sum(r['outbound'] for r in rs); B = sum(r['between'] for r in rs)
        print(f"  season: moves {M}  visits {V}  moves/visit {M/V:.2f}   "
              f"reconstructed = outbound {O} + between {B} = {O+B} "
              f"({100*(O+B)/M:.0f}% of actual moves)")
    pickle.dump(out, open('/mnt/d/kaggle/kaggriculture/ceiling_lab/spatial.pkl', 'wb'))
    print('\nsaved spatial.pkl')
