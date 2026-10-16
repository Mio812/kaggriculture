# -*- coding: utf-8 -*-
"""Realized resource usage of vN22a, straight off the audited action tapes.

This is the RIGHT-HAND column of the diagnosis table: what our current agent actually
spends and produces.  Nothing here is ever fed back into the LP as a cap -- the LP is
constrained on INPUTS (unit-hours, tile-hours, wages, shed, cash) and its output targets
are compared against these numbers afterwards.

Categories (engine op names, from audit_runs.pkl['ops']):
  production = PLANT WATER HARVEST FERTILIZE FEED CARE COLLECT_FERTILIZER DIG BUILD_* PLACE
  movement   = MOVE
  hauling    = PICKUP DROP
  idle       = PASS
"""
import pickle

PKL = '/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl'
PROD = ('PLANT', 'WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE',
        'COLLECT_FERTILIZER', 'DIG', 'BUILD_PASTURE', 'BUILD_COOP', 'BUILD_SHED',
        'PLACE')
MOVE = ('MOVE',)
HAUL = ('PICKUP', 'DROP')
IDLE = ('PASS',)


def stats(run):
    o = {'production': 0, 'movement': 0, 'hauling': 0, 'idle': 0, 'other': 0}
    per_op = {}
    for d in range(30):
        for k, v in run['ops'][d].items():
            per_op[k] = per_op.get(k, 0) + v
            if k in PROD:
                o['production'] += v
            elif k in MOVE:
                o['movement'] += v
            elif k in HAUL:
                o['hauling'] += v
            elif k in IDLE:
                o['idle'] += v
            else:
                o['other'] += v
    th = {'planted': 0, 'free': 0, 'weed': 0, 'animal': 0, 'struct': 0, 'locked': 0}
    by_crop_days = {}
    for d in range(30):
        for k, v in run['tiles'][d].items():
            if k.startswith('C_'):
                th['planted'] += 24 * v
                by_crop_days[k[2:]] = by_crop_days.get(k[2:], 0) + v
            elif k == 'EMPTY':
                th['free'] += 24 * v
            elif k == 'WEED':
                th['weed'] += 24 * v
            elif k.startswith('A_'):
                th['animal'] += 24 * v
            elif k == 'LOCKED':
                th['locked'] += 24 * v
            else:
                th['struct'] += 24 * v
    th['unlocked'] = th['planted'] + th['free'] + th['weed'] + th['animal'] + th['struct']
    plants, places, sold, bought = {}, {}, {}, {}
    for d in range(30):
        for k, v in run['plants'][d].items():
            plants[k] = plants.get(k, 0) + v
        for k, v in run['places'][d].items():
            places[k] = places.get(k, 0) + v
        for k, v in run['sold'][d].items():
            sold[k] = sold.get(k, 0) + v
        for k, v in run['bought'][d].items():
            bought[k] = bought.get(k, 0) + v
    return dict(ops=o, per_op=per_op, tileh=th, tile_days=by_crop_days,
                plants=plants, places=places, sold=sold, bought=bought,
                unit_hours=sum(run['days'][d]['unit_hours_avail'] for d in range(30)),
                hires=[int(run['days'][d]['hires']) for d in range(30)],
                money=run['money'], opp=run['opp_money'],
                shed_peak=run.get('shed_peak'))


def load(label='vN22a solo'):
    runs = pickle.load(open(PKL, 'rb'))
    return stats([r for r in runs if r['label'] == label][0])


if __name__ == '__main__':
    for lab in ('vN22a solo', 'vN22a vs tape', 'r5 solo'):
        s = load(lab)
        o, th = s['ops'], s['tileh']
        tot = sum(o[k] for k in ('production', 'movement', 'hauling', 'idle', 'other'))
        print('=' * 96)
        print('%s   money $%.0f   unit-hours available %.0f   hands/day %s' % (
            lab, s['money'], s['unit_hours'], s['hires']))
        print('  unit-hours used  prod %5d  move %5d  haul %4d  idle %4d  other %3d  = %5d'
              % (o['production'], o['movement'], o['hauling'], o['idle'], o['other'], tot))
        print('  tile-hours       planted %6d  free %5d  weed %5d  animal %5d  struct %5d'
              '  | unlocked %6d  (planted %.1f%%)'
              % (th['planted'], th['free'], th['weed'], th['animal'], th['struct'],
                 th['unlocked'], 100.0 * th['planted'] / max(1, th['unlocked'])))
        print('  plantings %s = %d   animals %s = %d   shed peak %s'
              % (s['plants'], sum(s['plants'].values()), s['places'],
                 sum(s['places'].values()), s['shed_peak']))
        print('  sold %s = %d units' % (s['sold'], sum(s['sold'].values())))
        print('  bought %s' % s['bought'])
        print('  crop tile-days %s' % s['tile_days'])
