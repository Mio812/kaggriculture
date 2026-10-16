# 配对种子 gauntlet(0903): 商店抽签与农场 RNG 耦合 ⇒ 早期动作流一变, 同 seed 的店就重抽(1530000: i 抽到 3 家莓店 $77k, i2 抽到面包/披萨 $31k)
# ⇒ 对「改了早期动作」的变体, 有效样本 = 种子数, 不是局数. 用法: python paired_gauntlet.py base.py cand1.py [cand2.py ...]
#   环境: PG_SEEDS(默认 48) PG_SEED0(默认 1510000) PG_OPPS(默认 vT_kenjo158,vPK_iulian_s2821_99k)
# 输出: 每候选 均钱/胜率; 对 base 的配对差: 按种子聚合后的均差、SE(种子数)、中位差、更好的种子数
import os, sys, json, time, statistics, collections
import multiprocessing as mp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA
DEV = GA.DEV
N = int(os.environ.get('PG_SEEDS', '48')); S0 = int(os.environ.get('PG_SEED0', '1510000'))
SEEDS = [S0 + 10000 * i for i in range(N)]
OPPS = [o + '.py' for o in os.environ.get('PG_OPPS', 'vT_kenjo158,vPK_iulian_s2821_99k').split(',')]
def job(a):
    cand, opp, seed, seat = a
    try:
        if os.environ.get('PG_FIXED') == '1':
            import kagsim; kagsim.set_fixed_shops(True)   # 店抽签解耦(A/B 专用; 天梯真引擎仍是耦合的)
        me, op = GA.play(os.path.join(DEV, cand), os.path.join(DEV, opp), seed, seat)
        return cand, opp, seed, seat, me, op, None
    except Exception as e:
        return cand, opp, seed, seat, 0.0, 0.0, str(e)[:80]
def main():
    cands = sys.argv[1:]
    jobs = [(c, o, s, seat) for c in cands for o in OPPS for s in SEEDS for seat in (0, 1)]
    t0 = time.time()
    with mp.Pool(mp.cpu_count()) as pool:
        res = pool.map(job, jobs, chunksize=2)
    R = {}
    for c, o, s, seat, me, op, err in res:
        if err: print('ERR', c, o, s, seat, err)
        R[(c, o, s, seat)] = (me, op)
    if os.environ.get('PG_DUMP'):
        with open(os.environ['PG_DUMP'], 'a') as fh:
            for (c, o, s_, seat), v in R.items(): fh.write('%s,%s,%d,%d,%.0f,%.0f' % (c, o, s_, seat, v[0], v[1]) + chr(10))
    base = cands[0]
    for c in cands:
        ms = [R[(c, o, s, seat)][0] for o in OPPS for s in SEEDS for seat in (0, 1)]
        ws = sum(1 for o in OPPS for s in SEEDS for seat in (0, 1) if R[(c, o, s, seat)][0] > R[(c, o, s, seat)][1])
        line = '%-22s 均钱 %6.0f  胜 %3d/%3d' % (c, sum(ms) / len(ms), ws, len(ms))
        if c != base:
            per_seed = []; per_seed_w = []
            for s in SEEDS:
                d = [R[(c, o, s, seat)][0] - R[(base, o, s, seat)][0] for o in OPPS for seat in (0, 1)]
                per_seed.append(sum(d) / len(d))
                w = [(1 if R[(c, o, s, seat)][0] > R[(c, o, s, seat)][1] else 0) - (1 if R[(base, o, s, seat)][0] > R[(base, o, s, seat)][1] else 0) for o in OPPS for seat in (0, 1)]
                per_seed_w.append(sum(w) / len(w))
            if os.environ.get('PG_METRIC') == 'win': per_seed = [100.0 * x for x in per_seed_w]   # 胜率差(百分点)
            mean = sum(per_seed) / len(per_seed)
            se = (statistics.pstdev(per_seed) / (len(per_seed) ** 0.5)) if len(per_seed) > 1 else 0.0
            better = sum(1 for x in per_seed if x > 0)
            line += '  | vs %s: 配对均差 %+6.0f  SE(种子) %5.0f  中位 %+6.0f  更好种子 %d/%d  %s' % (base, mean, se, statistics.median(per_seed), better, len(per_seed), '★' if abs(mean) > 2 * se and se > 0 else '', ) + ('  胜率差 %+.1fpp' % (100.0 * sum(per_seed_w) / len(per_seed_w)) if os.environ.get('PG_METRIC') != 'win' else '')
        print(line)
    print('(%d 种子 × %d 对手 × 2 席 = %d 局/候选, %.0fs, 店抽签 %s)' % (len(SEEDS), len(OPPS), len(SEEDS) * len(OPPS) * 2, time.time() - t0, '固定' if os.environ.get('PG_FIXED') == '1' else '耦合'))
if __name__ == '__main__':
    main()
