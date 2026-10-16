# -*- coding: utf-8 -*-
"""Generate one perturbed plan set from P0 (per town+seat), and report delivery.

usage:  mkpert.py <name>            -> writes plans/<name>/*.json
        mkpert.py --list
"""
import json, os, sys
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/climb_lab')
import lib

PERTS = {
    # id: (human label, spec, (crop-or-field, d0, d1, requested delta) for the delivery check)
    'p1_wheat_early': ('wheat tiles +2 on d5-15',
                       dict(kind='crop', crop='WHEAT', delta=2, d0=5, d1=15), ('WHEAT', 5, 15, 2)),
    'p2_wheat_late': ('wheat tiles +2 on d16-26',
                      dict(kind='crop', crop='WHEAT', delta=2, d0=16, d1=26), ('WHEAT', 16, 26, 2)),
    'p3_straw': ('strawberry tiles +3 from d6',
                 dict(kind='crop', crop='STRAWBERRY', delta=3, d0=6), ('STRAWBERRY', 6, 29, 3)),
    'p4_cow': ('one extra cow from d8',
               dict(kind='herd', sp='COW', delta=1, d0=8), ('COW', 8, 29, 1)),
    'p5_sheep': ('one extra sheep from d10',
                 dict(kind='herd', sp='SHEEP', delta=1, d0=10), ('SHEEP', 10, 29, 1)),
    'p6_melon': ('melon tiles +3 from d3',
                 dict(kind='crop', crop='MELON', delta=3, d0=3), ('MELON', 3, 29, 3)),
    'p7_hands': ('hands +1 from d10 (cap 12)',
                 dict(kind='hands', delta=1, d0=10, cap=12), ('hands', 10, 29, 1)),
    'p8_land': ('every land purchase 1 day earlier',
                dict(kind='land_early', n=1), (None, 0, 29, 0)),
}


def build(name):
    label, spec, chk = PERTS[name]
    keys = [k for k, R, ok, orf, s in lib.matches('ABCDT')]
    for k in keys:
        lib.save_plan(name, k, lib.perturb(lib.load_plan('P0', k), spec))
    print('%-16s %-38s %d plans' % (name, label, len(keys)))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--list':
        for k, (l, s, c) in PERTS.items():
            print('%-16s %s' % (k, l))
    else:
        for n in (sys.argv[1:] or list(PERTS)):
            build(n)
