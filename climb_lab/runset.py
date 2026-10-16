# -*- coding: utf-8 -*-
"""Run one plan-set (a directory under plans/) through the rulers; cache results.

usage: runset.py <setname> <rulers> [--agent vN40a.py] [--knobs '{"pv_plant":2}']
                 [--tag NAME] [--dev] [--procs 6]
Writes res/<tag>.json  = {key: {me, op, diff}}  (+ dev rows when --dev).
"""
import argparse, json, os, sys, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/climb_lab')
import lib


def run_set(setname, rulers, agent='vN40a.py', knobs=None, want_dev=False, procs=6):
    ms = lib.matches(rulers)
    jobs = []
    for k, R, ok, orf, s in ms:
        pf = lib.plan_path(setname, k) if setname != 'NONE' else ''
        if pf and not os.path.exists(pf):
            raise SystemExit('missing plan %s' % pf)
        jobs.append((k, agent, pf, ok, orf, s, knobs, want_dev))
    res = lib.run(jobs, procs)
    return {r['key']: r for r in res}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('setname')
    ap.add_argument('rulers', nargs='?', default='ABCD')
    ap.add_argument('--agent', default='vN40a.py')
    ap.add_argument('--knobs', default='')
    ap.add_argument('--tag', default=None)
    ap.add_argument('--dev', action='store_true')
    ap.add_argument('--procs', type=int, default=6)
    ap.add_argument('--vs', default=None, help='res/<tag>.json to pair against')
    A = ap.parse_args()
    kn = json.loads(A.knobs) if A.knobs else None
    tag = A.tag or A.setname
    t0 = time.time()
    res = run_set(A.setname, A.rulers, A.agent, kn, A.dev, A.procs)
    os.makedirs(os.path.join(lib.LAB, 'res'), exist_ok=True)
    json.dump(res, open(os.path.join(lib.LAB, 'res', tag + '.json'), 'w'), default=float)
    print('%s (%s, agent=%s, knobs=%s) %d games %.0fs' % (tag, A.setname, A.agent, kn, len(res), time.time() - t0))
    if A.vs:
        base = json.load(open(os.path.join(lib.LAB, 'res', A.vs + '.json')))
        print(lib.fmt('  vs %s' % A.vs, lib.paired(res, base), 'ABCDT'))
    if A.dev:
        fid = lib.fidelity_rows([r['dev'] for r in res.values() if r.get('dev')])
        print('  fidelity  signed mean (plan - achieved); + = under-deliver')
        for k in ('plant STRAW', 'plant MELON', 'plant WHEAT', 'plant TOMAT',
                  '+seed STRAW', '+seed MELON', '+seed WHEAT', '+seed TOMAT',
                  'herd COW', 'herd SHEEP', 'herd GOOSE', 'hands'):
            if k in fid:
                m, a, w = fid[k]
                print('    %-12s %+7.3f   |.| %6.3f   worst %+d' % (k, m, a, w))


if __name__ == '__main__':
    main()
