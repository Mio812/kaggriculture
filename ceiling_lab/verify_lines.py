"""Verify the hand-derived production schedules against the real engine (kagsim).
One farmer, one tile, explicit action tape. Reports units harvested per line."""
import sys
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim

PASS = ['PASS']
NOOP = {'farmer': PASS, 'hands': [], 'market': []}


def run(tape, buys, tile=(4, 4), days=30, seedbuy=None):
    """tape: dict (day,slot)->action for the farmer. buys: market orders at step 0.
    NOTE the engine order inside a step is unit-actions THEN market, so day-0 actions
    are shifted by +1 hour: the seeds/animals bought at step 0 only exist from step 1."""
    tape = {((d, h + 1) if d == 0 else (d, h)): a for (d, h), a in tape.items()}
    g = kagsim.Game(12345)
    got = {}
    for step in range(719):
        d, h = divmod(step, 24)
        act = {'farmer': PASS, 'hands': [], 'market': []}
        if step == 0 and buys:
            act['market'] = buys
        if (d, h) in tape:
            act['farmer'] = tape[(d, h)]
        g.step(act, NOOP)
        if g.done:
            break
    o = g.observe(0)
    return o['private']['shed'], o['farms'][0]['money'], o


def water_sched(days_off, crop, plant_day=0, extra=None, harvest_day=None, fert_days=()):
    """Build a farmer tape standing on the spawn tile (4,4) all season."""
    tape = {}
    tape[(plant_day, 0)] = ['PLANT', crop]
    for k, off in enumerate(days_off):
        d = plant_day + off
        slot = 1 if off == 0 else 0
        if d in [plant_day + f for f in fert_days]:
            tape[(d, slot)] = ['FERTILIZE']
            tape[(d, slot + 1)] = ['WATER']
        else:
            tape[(d, slot)] = ['WATER']
    if harvest_day is not None:
        tape[(plant_day + harvest_day, 8)] = ['HARVEST']
    return tape


print("=== one-shot crops (farmer stands on (4,4), no fertilizer) ===")
# WHEAT: plant d0, water d0,d2,d3,d4 -> expect 4
t = water_sched([0, 2, 3, 4], 'WHEAT', harvest_day=4)
shed, money, o = run(t, [['BUY_SEED', 'WHEAT', 1]])
print("WHEAT no-fert, waters d0,2,3,4, harvest d4 ->", shed['WHEAT'], "(model 4)")

# CARROT: plant d0, water d0,d2,d3 -> expect 3
t = water_sched([0, 2, 3], 'CARROT', harvest_day=3)
shed, money, o = run(t, [['BUY_SEED', 'CARROT', 1]])
print("CARROT no-fert, waters d0,2,3, harvest d3 ->", shed['CARROT'], "(model 3)")

# MELON: plant d0, water d0,2,4,6,7,8,9,10, harvest d10 -> expect 6
t = water_sched([0, 2, 4, 6, 7, 8, 9, 10], 'MELON', harvest_day=10)
shed, money, o = run(t, [['BUY_SEED', 'MELON', 1]])
print("MELON no-fert, waters d0,2,4,6,7,8,9,10, harvest d10 ->", shed['MELON'], "(model 6)")

# MELON minimal: can we skip a bonus water? waters d0,2,4,6,7,8,9 + harvest d10 -> 5?
t = water_sched([0, 2, 4, 6, 7, 8, 9], 'MELON', harvest_day=10)
shed, money, o = run(t, [['BUY_SEED', 'MELON', 1]])
print("MELON 7 waters (no water on d10), harvest d10 ->", shed['MELON'], "(model 5)")

# one-shot crops WITH fertilizer
t = {}
t[(0, 0)] = ['PLANT', 'WHEAT']; t[(0, 1)] = ['WATER']
t[(2, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(2, 1)] = ['FERTILIZE']; t[(2, 2)] = ['WATER']
t[(3, 0)] = ['WATER']; t[(4, 0)] = ['WATER']; t[(4, 1)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'WHEAT', 1], ['BUY_PRODUCT', 'FERTILIZER', 2]])
print("WHEAT +1 fert (d2), waters d0,2,3,4 ->", shed['WHEAT'], "(model 6)")

t = {}
t[(0, 0)] = ['PLANT', 'CARROT']; t[(0, 1)] = ['WATER']
t[(2, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(2, 1)] = ['FERTILIZE']; t[(2, 2)] = ['WATER']
t[(3, 0)] = ['WATER']; t[(3, 1)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'CARROT', 1], ['BUY_PRODUCT', 'FERTILIZER', 2]])
print("CARROT +1 fert (d2), waters d0,2,3 ->", shed['CARROT'], "(model 4)")

t = {}
t[(0, 0)] = ['PLANT', 'MELON']; t[(0, 1)] = ['WATER']
for d in (2, 4):
    t[(d, 0)] = ['WATER']
t[(6, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(6, 1)] = ['FERTILIZE']; t[(6, 2)] = ['WATER']
t[(7, 0)] = ['WATER']; t[(8, 0)] = ['WATER']
t[(10, 0)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'MELON', 1], ['BUY_PRODUCT', 'FERTILIZER', 2]])
print("MELON +1 fert (d6), waters d0,2,4,6,7,8, harvest d10 ->", shed['MELON'], "(model 6)")

print()
print("=== ongoing crops: production fires at END of day D+first-1 ===")
# TOMATO: productions at end of d7,8,9,10 -> water+fert those days; harvest d9 and d11
t = {}
t[(0, 0)] = ['PLANT', 'TOMATO']
t[(0, 1)] = ['WATER']
for d in (2, 4, 6):
    t[(d, 0)] = ['WATER']
t[(7, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(7, 1)] = ['FERTILIZE']; t[(7, 2)] = ['WATER']
t[(8, 0)] = ['WATER']
t[(9, 0)] = ['WATER']; t[(9, 1)] = ['HARVEST']
t[(10, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(10, 1)] = ['FERTILIZE']; t[(10, 2)] = ['WATER']
t[(11, 0)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'TOMATO', 1], ['BUY_PRODUCT', 'FERTILIZER', 4]])
print("TOMATO +fert (fert d7,d10; harvest d9,d11) ->", shed['TOMATO'], "(model 8)")

t = {}
t[(0, 0)] = ['PLANT', 'TOMATO']; t[(0, 1)] = ['WATER']
for d in (2, 4, 6, 8, 10):
    t[(d, 0)] = ['WATER']
t[(9, 0)] = ['HARVEST']
t[(11, 0)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'TOMATO', 1]])
print("TOMATO no-fert (waters d0,2,4,6,8,10; harvest d9,d11) ->", shed['TOMATO'], "(model 4)")

# STRAWBERRY: productions at end of d9,11,13,15 -> water+fert d9,11,13,15
t = {}
t[(0, 0)] = ['PLANT', 'STRAWBERRY']; t[(0, 1)] = ['WATER']
for d in (2, 4, 6, 8):
    t[(d, 0)] = ['WATER']
t[(9, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(9, 1)] = ['FERTILIZE']; t[(9, 2)] = ['WATER']
t[(11, 0)] = ['WATER']
t[(12, 0)] = ['HARVEST']
t[(13, 0)] = ['PICKUP', 'FERTILIZER', 1]; t[(13, 1)] = ['FERTILIZE']; t[(13, 2)] = ['WATER']
t[(15, 0)] = ['WATER']
t[(16, 0)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'STRAWBERRY', 1], ['BUY_PRODUCT', 'FERTILIZER', 4]])
print("STRAWBERRY +fert (fert d9,d13; harvest d12,d16) ->", shed['STRAWBERRY'], "(model 8)")

t = {}
t[(0, 0)] = ['PLANT', 'STRAWBERRY']; t[(0, 1)] = ['WATER']
for d in (2, 4, 6, 8, 10, 12, 14):
    t[(d, 0)] = ['WATER']
t[(16, 0)] = ['HARVEST']
shed, money, o = run(t, [['BUY_SEED', 'STRAWBERRY', 1]])
print("STRAWBERRY no-fert (harvest d16) ->", shed['STRAWBERRY'], "(model 4)")

print()
print("=== animals: one goose, fed+cared every day ===")
for animal, prod, first in (('GOOSE', 'EGG', 4), ('COW', 'MILK', 8), ('SHEEP', 'WOOL', 6)):
    t = {}
    t[(0, 0)] = ['PICKUP', animal, 1]
    t[(0, 1)] = ['BUILD_COOP'] if animal == 'GOOSE' else ['BUILD_PASTURE']
    t[(0, 2)] = ['PLACE', animal]
    for d in range(0, 30):
        base = 3 if d == 0 else 0
        t[(d, base + 0)] = ['PICKUP', 'WHEAT', 1]
        t[(d, base + 1)] = ['FEED']
        t[(d, base + 2)] = ['CARE']
        t[(d, base + 3)] = ['COLLECT_FERTILIZER']
        t[(d, base + 4)] = ['HARVEST']
    buys = [['BUY_ANIMAL', animal, 1], ['BUY_PRODUCT', 'WHEAT', 40]]
    shed, money, o = run(t, buys)
    print(f"{animal}: {prod}={shed[prod]} FERT={shed['FERTILIZER']} wheat_left={shed['WHEAT']}")
