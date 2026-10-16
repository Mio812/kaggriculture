# 验收尺子(USER 0902 定):对现役两条磁带(kenjo/iulian)+ 活体段 6 条最新磁带, 3 种子 × 双席; 报 W-L / 我方均钱 / 对手均钱
# 通过标准: 赢多数 且 我方均钱 >= 90k. kagsim 多进程(与官方引擎逐位一致); 用法: python accept_gauntlet.py cand.py [cand2.py ...]
import os, sys, json, time
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
DEV = GA.DEV
SEEDS = [1510000, 1520000, 1530000]
def opponents():
    pool = json.load(open('/mnt/d/kaggle/data/opp_live/pool.json'))
    ops = ['vT_kenjo158.py', 'vPK_iulian_s2821_99k.py'] + [nm + '.py' for nm in pool[:6]]
    return [o for o in ops if os.path.exists(os.path.join(DEV, o))]
def job(a):
    cand, opp, seed, seat = a
    try:
        me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, opp), seed, seat)
        return cand, opp, me, op, None
    except Exception as e:
        return cand, opp, 0.0, 0.0, str(e)[:80]
def main():
    cands = sys.argv[1:]
    ops = opponents()
    jobs = [(c, o, s, seat) for c in cands for o in ops for s in SEEDS for seat in (0, 1)]
    t0 = time.time()
    with mp.Pool(mp.cpu_count()) as pool:
        res = pool.map(job, jobs, chunksize=2)
    for c in cands:
        print('== %s ==' % c)
        W = L = 0; ms = []; os_ = []
        for o in ops:
            r = [x for x in res if x[0] == c and x[1] == o]
            w = sum(1 for x in r if x[2] > x[3]); l = sum(1 for x in r if x[2] < x[3])
            me = sum(x[2] for x in r) / max(1, len(r)); op = sum(x[3] for x in r) / max(1, len(r))
            err = [x[4] for x in r if x[4]]
            print('  %-28s %d-%d  我 %6.0f 对 %6.0f 差 %+7.0f %s' % (o[:-3][:28], w, l, me, op, me - op, ('ERR ' + err[0]) if err else ''))
            W += w; L += l; ms += [x[2] for x in r]; os_ += [x[3] for x in r]
        mm = sum(ms) / max(1, len(ms)); mo = sum(os_) / max(1, len(os_))
        verdict = 'PASS' if (W > L and mm >= 90000) else 'FAIL'
        print('  合计 %d-%d  我方均钱 %.0f  对手均钱 %.0f  差 %+.0f  → 验收 %s (赢多数 且 我方≥90k)' % (W, L, mm, mo, mm - mo, verdict))
    print('(%.0fs)' % (time.time() - t0))
if __name__ == '__main__':
    main()
