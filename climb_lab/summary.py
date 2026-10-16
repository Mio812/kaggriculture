# -*- coding: utf-8 -*-
"""One table: every arm paired against its own tracking-P0 baseline."""
import json, os, sys
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/climb_lab')
import lib

RES = os.path.join(lib.LAB, 'res')
ROWS = [
    # (label, cand_tag, base_tag)
    ('tracking-P0   vs vN22a', 'P0', 'parent'),
    ('P0 pv_plant=2 vs P0', 'P0_pv2', 'P0'),
    ('P0 pv_plant=4 vs P0', 'P0_pv4', 'P0'),
    ('P0 pv_plant=8 vs P0', 'P0_pv8', 'P0'),
    ('P0 prepass r=0 vs P0', 'P0_pp0', 'P0'),
    ('P0 prepass r=1 vs P0', 'P0_pp1', 'P0'),
    ('P0 prepass r=2 vs P0', 'P0_pp2', 'P0'),
    ('P0 prepass r=99 vs P0', 'P0_pp99', 'P0'),
    ('1 wheat+2 d5-15', 'p1_wheat_early', 'P0'),
    ('2 wheat+2 d16-26', 'p2_wheat_late', 'P0'),
    ('3 straw+3 d6+', 'p3_straw', 'P0'),
    ('4 cow+1 d8+', 'p4_cow', 'P0'),
    ('5 sheep+1 d10+', 'p5_sheep', 'P0'),
    ('6 melon+3 d3+', 'p6_melon', 'P0'),
    ('7 hands+1 d10+', 'p7_hands', 'P0'),
    ('8 land 1d earlier', 'p8_land', 'P0'),
    ('1 wheat+2 @pv4', 'p1_wheat_early_pv4', 'P0_pv4'),
    ('3 straw+3 @pv4', 'p3_straw_pv4', 'P0_pv4'),
    ('6 melon+3 @pv4', 'p6_melon_pv4', 'P0_pv4'),
    ('1 wheat+2 @prepass0', 'p1_wheat_early_pp0', 'P0_pp0'),
    ('3 straw+3 @prepass0', 'p3_straw_pp0', 'P0_pp0'),
    ('6 melon+3 @prepass0', 'p6_melon_pp0', 'P0_pp0'),
]

def load(t):
    p = os.path.join(RES, t + '.json')
    return json.load(open(p)) if os.path.exists(p) else None

hdr = '%-24s | %-22s | %-22s | %-22s | %-20s' % (
    'arm (paired vs base)', 'A ourband  n=8', 'B newpool  n=11', 'C v48  n=12', 'D mirror n=48 VETO')
print(hdr); print('-' * len(hdr))
for lab, ct, bt in ROWS:
    C, B = load(ct), load(bt)
    if C is None or B is None:
        continue
    s = lib.paired(C, B)
    cells = []
    for R in 'ABCD':
        if R in s:
            o = s[R]
            cells.append('%+7.0f+-%-5.0f %2d/%-2d' % (o['delta'], o['se'], o['pos'], o['n']))
        else:
            cells.append(' ' * 22)
    print('%-24s | %-22s | %-22s | %-22s | %-20s' % (lab, cells[0], cells[1], cells[2], cells[3]))
print()
print('rule: keep only if positive on A and B and not worse on D.')
for lab, ct, bt in ROWS[8:16]:
    C, B = load(ct), load(bt)
    s = lib.paired(C, B)
    ok = s['A']['delta'] > 0 and s['B']['delta'] > 0 and s['D']['delta'] >= 0
    print('   %-22s A %+7.0f  B %+7.0f  D %+7.0f   -> %s'
          % (lab, s['A']['delta'], s['B']['delta'], s['D']['delta'], 'KEEP' if ok else 'drop'))
