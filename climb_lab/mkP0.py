# -*- coding: utf-8 -*-
"""Extract P0 = vN22a's own realized trajectory, one plan per (town, seat)."""
import json, os, sys, time
from multiprocessing import Pool
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/climb_lab')
import lib

def main():
    rulers = sys.argv[1] if len(sys.argv) > 1 else 'ABCDT'
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    ms = lib.matches(rulers)
    os.makedirs(os.path.join(lib.LAB, 'plans', 'P0'), exist_ok=True)
    jobs = [(k, ok, orf, s, 'vN22a.py') for k, R, ok, orf, s in ms]
    t0 = time.time()
    with Pool(procs) as p:
        res = p.map(lib.extract, jobs)
    out = {r['key']: r for r in res}
    json.dump(out, open(os.path.join(lib.LAB, 'P0_parent.json'), 'w'), indent=1)
    print('extracted %d plans in %.0fs' % (len(res), time.time() - t0))
    for R in 'ABCDT':
        ks = [k for k in out if k.startswith(R + '_')]
        if ks:
            print('  %s n=%d  vN22a me=%.0f op=%.0f diff=%+.0f' % (
                R, len(ks), sum(out[k]['me'] for k in ks) / len(ks),
                sum(out[k]['op'] for k in ks) / len(ks),
                sum(out[k]['me'] - out[k]['op'] for k in ks) / len(ks)))

if __name__ == '__main__':
    main()
