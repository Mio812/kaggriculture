# 跑 12 个高分席位, 统计【老师动作映射不进我方候选集】时那个动作是什么。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import teacher_run as TR

DEV = '/home/mio/kaggriculture/dev'
TR.ARMS['M'] = DEV + '/vNE6_bc.py'
MISSDIR = '/home/mio/kaggriculture/bcdata/miss'
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')


def one(args):
    eid, seat, i = args
    mf = '%s/m_%d_%d.jsonl' % (MISSDIR, eid, seat)
    if os.path.exists(mf):
        os.remove(mf)
    os.environ['BC_MISS'] = mf
    os.environ['BC_DUMP'] = '/dev/null'
    os.environ['BC_RATE'] = '1.0'
    os.environ['BC_ERR'] = '/dev/null'
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import grand_arena as GA
    mod = GA.load_agent(TR.ARMS['M'], 'm%d' % i)
    d = json.load(open(TR.GOLD + '/%d.json' % eid))
    steps = d['steps']
    obss = []
    acts = []
    for t in range(len(steps)):
        c = steps[t][seat] if len(steps[t]) > seat else None
        o = (c or {}).get('observation') or None
        if o is not None and 'player' not in o:
            o['player'] = seat
        obss.append(o)
        acts.append((c or {}).get('action') or None)
    for t in range(len(steps)):
        o, a = obss[t], acts[t]
        if o is None or a is None or 'farms' not in o:
            continue
        try:
            u = TR.units_of(o)
        except Exception:
            continue
        ops = ([a.get('farmer')] + list(a.get('hands') or []))
        ops = ops[:len(u)] + [None] * max(0, len(u) - len(ops))
        mod._TEACHER['ops'] = ops
        mod._TEACHER['tgt'] = [u[j] if ops[j] else None for j in range(len(u))]
        try:
            mod.agent(o)
        except Exception:
            pass
    return eid


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(MISSDIR, exist_ok=True)
    L = TR.teacher_list(2700)[:12]
    print('取 %d 个高分席位 (%.0f-%.0f 分)' % (len(L), L[-1][2], L[0][2]), flush=True)
    with Pool(6) as P:
        list(P.imap_unordered(one, [(e, s, i) for i, (e, s, sc, dt) in enumerate(L)]))

    miss = collections.Counter()
    missday = collections.Counter()
    have = collections.Counter()
    n = 0
    for f in glob.glob(MISSDIR + '/*.jsonl'):
        for line in open(f):
            r = json.loads(line)
            for op, arg, mine in r['miss']:
                n += 1
                k = op if op not in MOVES else 'MOVE'
                lab = k + (('/' + arg) if arg and k in ('PLANT', 'PLACE', 'BUY_PRODUCT', 'SELL', 'PICKUP') else '')
                miss[lab] += 1
                missday[(lab, r['d'] // 6)] += 1
                for m in mine:
                    have[m] += 1
    print('\n=== 老师那一轮做了什么, 而我方菜单给不出(共 %d 个单位-轮次) ===' % n)
    for k, v in miss.most_common(18):
        print('   %-22s %7d  %5.1f%%' % (k, v, 100.0 * v / max(1, n)))
    print('\n=== 同一批轮次里, 我方菜单当时【能】给出的动作种类 ===')
    for k, v in have.most_common(12):
        print('   %-22s %7d' % (k, v))
