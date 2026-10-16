# -*- coding: utf-8 -*-
"""The DIAGNOSIS TABLE: LP target vs our current realized, per resource and per output.

The LP was constrained on inputs only.  Every gap below is therefore a statement about
our EXECUTOR, not a constraint we imposed -- which is the whole point of the exercise.

Realized column: vN22a.  'audit' = the single instrumented run in ceiling_lab/audit_runs.pkl
(seed 300001 solo / vs tape); '4-city' = the 4-town audit means quoted in RUNS L797/L1349.
"""
import json
import sys

sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/planv1_lab')
import realized as RZ
import make_plan_v1 as MP

RES = '/mnt/d/kaggle/kaggriculture/planv1_lab/plans/plan_v1_resources.json'
PLAN = '/mnt/d/kaggle/kaggriculture/planv1_lab/plans/plan_v1.json'

# 4-city audit means (RUNS L797 / L1349) -- these ARE the input budget the LP was given
CITY4 = dict(unit_hours=7476, production=2470, movement=4091, hauling=410, idle=505,
             tileh_planted=26863, tileh_free=5642, tileh_weed=3558, tileh_unlocked=44550,
             units=1370, plantings=150, animals=15)


def row(label, target, realized, unit='', note=''):
    if target is None:
        t = '   --   '
    else:
        t = '%9.0f' % target
    r = '%9.0f' % realized if realized is not None else '   --   '
    gap = ''
    if target is not None and realized:
        gap = '%+8.0f  (%+.0f%%)' % (target - realized, 100.0 * (target - realized) / abs(realized))
    print('  %-34s %10s %10s   %-20s %s' % (label, t, r, gap, note))


def main():
    R = json.load(open(RES))
    P = json.load(open(PLAN))
    a = RZ.load('vN22a solo')
    t = RZ.load('vN22a vs tape')
    print('plan v1 LP-internal money $%s   (LP revenue $%s, costs $%s)'
          % (f"{P['meta']['lp_money']:,}", f"{P['meta']['lp_revenue']:,}",
             f"{P['meta']['lp_costs']:,}"))
    print()
    print('  %-34s %10s %10s   %-20s %s'
          % ('', 'LP TARGET', 'REALIZED', 'GAP (target-real)', 'binding input / note'))
    print('  ' + '-' * 100)

    print('  --- RESOURCES (these are the constraints; the LP may sit below them) ---')
    row('unit-hours, season total', R['unit_hours'], CITY4['unit_hours'],
        note='cap 7,476: SLACK 1,327')
    row('  of which overhead (move+haul)', R['overhead_hours'],
        CITY4['movement'] + CITY4['hauling'], note='LP charges 12.8 h/unit-day')
    row('  of which production', R['prod_hours'], CITY4['production'],
        note='LP: +11%% more production hours')
    row('  of which idle', R['idle_hours'], CITY4['idle'],
        note='LP leaves 0; we burn 505')
    row('unit-days (1 + hands)', R['unit_days'], 30 * (1 + sum(a['hires']) / 30.0),
        note='')
    row('mean hands/day', sum(R['hands']) / 30.0, sum(a['hires']) / 30.0,
        note='cap 12 NOT binding: fib wage stops it at ~8')
    row('wages, season', R['wages'], None, note='fib; LP $3,339')
    row('tile-hours: crops + animals', R['tile_hours'],
        CITY4['tileh_planted'] + (CITY4['tileh_unlocked'] - CITY4['tileh_planted']
                                  - CITY4['tileh_free'] - CITY4['tileh_weed']),
        note='cap 40,992: slack 1,544')
    row('tile-hours: free/idle', 0.0, CITY4['tileh_free'],
        note='LP leaves none free')
    row('tile-hours: weed loss', CITY4['tileh_weed'], CITY4['tileh_weed'],
        note='input: 23 usable tiles/quadrant')
    row('tile-hours unlocked', R['unlocked_tile_hours'], CITY4['tileh_unlocked'],
        note='LP buys land earlier (d7/d9/d13)')
    row('shed peak (cap 100)', 100, a['shed_peak'], note='shed binds 14/30 days in the LP')
    row('opening cash', 3000, 3000, note='cash>=0 binds through d12')

    print('  --- OUTPUTS (never constrained; the gap is the DIAGNOSIS) ---')
    tot_plant = sum(R['plantings'].values())
    row('plantings, season total', tot_plant, CITY4['plantings'],
        note='audit run: %d' % sum(a['plants'].values()))
    for c in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO'):
        row('  ' + c, R['plantings'].get(c, 0), a['plants'].get(c, 0))
    row('animals, peak herd', sum(R['animals'].values()), CITY4['animals'],
        note='LP: %s' % {k: round(v) for k, v in R['animals'].items()})
    for s in ('COW', 'SHEEP', 'GOOSE'):
        row('  ' + s, R['animals'].get(s, 0),
            max(P['days'][d]['herd'][s] for d in range(30)) * 0 + a['places'].get(s, 0))
    row('crop tile-days', sum(R['crop_tiledays'].values()),
        sum(a['tile_days'].values()))
    for c in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO'):
        row('  ' + c, R['crop_tiledays'].get(c, 0), a['tile_days'].get(c, 0))
    print('  --- UNITS SOLD (LP season plan vs realized; never constrained) ---')
    ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER',
             'WHEAT', 'CARROT')
    row('units sold, season total', sum(R['sells'].values()), CITY4['units'],
        note='audit run: %d (solo) / %d (vs tape)'
             % (sum(a['sold'].values()), sum(t['sold'].values())))
    for it in ITEMS:
        row('  ' + it, R['sells'].get(it, 0), a['sold'].get(it, 0),
            note='tape run %d' % t['sold'].get(it, 0))
    row('WHEAT bought (feed)', R['buys'].get('WHEAT', 0), a['bought'].get('WHEAT', 0))
    row('FERTILIZER bought', R['buys'].get('FERTILIZER', 0),
        a['bought'].get('FERTILIZER', 0))
    print()
    print('  LP money $%.0f  revenue $%.0f  costs $%.0f  damage-to-opponent $%.0f'
          % (R['money'], R['revenue'], R['costs'], R['damage']))
    print('  realized (audit): solo money $%.0f ; vs one ladder tape $%.0f (opp $%.0f)'
          % (a['money'], t['money'], t['opp']))


if __name__ == '__main__':
    main()
