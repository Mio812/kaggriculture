# R2 = 反应式公开对手(v_pk58 / v48_agent / v_ik), 配对种子 x 双席, 与 vN22a 同尺配对.
# R3 = 镜像(候选 vs vN22a 本尊), 双席 —— 否决闸: 不许净负.
# 用法: python r23_arena.py R2|R3 '<knobs json>'
import os, sys, json, statistics as st, multiprocessing as mp

DEV = '/home/mio/kaggriculture/dev'
CAND = os.environ.get('AB_ME', 'vN30a.py')   # 候选文件(默认 vN30a)


def _play(args):
    ag, knobs, opp, seed, seat = args
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import kagsim, grand_arena as GA
    a = GA.load_agent(os.path.join(DEV, ag), 'c')
    if knobs: a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, opp), 'o')
    if opp.startswith('vN30a') or opp.startswith('vN22a'):
        pass
    g = kagsim.Game(seed)
    for _ in range(719):
        if seat == 0: g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else: g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    f = g.observe(seat)['farms']
    return f[seat]['money'], f[1 - seat]['money']


def main():
    mode = sys.argv[1]
    kl = [json.loads(a_) for a_ in sys.argv[2:]] or [{'sched_mode': 1}]
    knobs = kl[0]
    if mode == 'R2':
        opps = ['v_pk58.py', 'v48_agent.py', 'v_ik.py']
        seeds = [b + i * 37 for b in (1510000, 1520000, 1530000) for i in range(6)]
        arms = [('vN22a.py', {})] + [(CAND, k) for k in kl]
    else:
        opps = ['vN22a.py']
        seeds = [b + i * 37 for b in (1510000, 1520000, 1530000, 1540000, 1550000, 1560000) for i in range(4)]
        arms = [(CAND, knobs)]
    jobs = [(ag, kn, op, sd, se) for ag, kn in arms for op in opps for sd in seeds for se in (0, 1)]
    with mp.Pool(4) as pool:
        out = pool.map(_play, jobs)
    R = {}
    for j, r in zip(jobs, out): R[(j[0], json.dumps(j[1], sort_keys=True), j[2], j[3], j[4])] = r
    print('%s  候选 = vN30a %s' % (mode, knobs))
    if mode == 'R2':
        kp = json.dumps({}, sort_keys=True)
        print('%-13s %-30s %9s %9s %9s | %12s %7s %6s' % ('对手', '变体', '我方均钱', '对手均钱', 'Δ钱差', 'Δ差vs父', '配对正', '胜'))
        for kn in [None] + kl:
            kc = kp if kn is None else json.dumps(kn, sort_keys=True)
            ag = 'vN22a.py' if kn is None else CAND
            lab = 'parent vN22a' if kn is None else json.dumps(kn)[:30]
            allp = []
            for op in opps:
                dp, dc, mec, opc = [], [], [], []
                for sd in seeds:
                    for se in (0, 1):
                        a0 = R[('vN22a.py', kp, op, sd, se)]; a1 = R[(ag, kc, op, sd, se)]
                        dp.append(a0[0] - a0[1]); dc.append(a1[0] - a1[1])
                        mec.append(a1[0]); opc.append(a1[1])
                dd = [u - v for u, v in zip(dc, dp)]; allp += dd
                se_ = st.stdev(dd) / len(dd) ** 0.5 if kn is not None else 0.0
                print('%-13s %-30s %9.0f %9.0f %9.0f | %+7.0f±%-5.0f %3d/%2d %3d/%2d' % (
                    op, lab, st.mean(mec), st.mean(opc), st.mean(dc), st.mean(dd), se_,
                    sum(1 for x in dd if x > 0), len(dd), sum(1 for x in dc if x > 0), len(dc)))
            print('%-13s %-30s %54s %+7.0f±%-5.0f %3d/%2d' % ('  合计', lab, '', st.mean(allp),
                  st.stdev(allp) / len(allp) ** 0.5 if kn is not None else 0.0,
                  sum(1 for x in allp if x > 0), len(allp)))
    else:
        kc = json.dumps(knobs, sort_keys=True)
        d = []; me = []; op = []
        for sd in seeds:
            for se in (0, 1):
                a1 = R[(CAND, kc, 'vN22a.py', sd, se)]
                d.append(a1[0] - a1[1]); me.append(a1[0]); op.append(a1[1])
        print('镜像 vs vN22a: 我方均钱 %.0f 对方均钱 %.0f  钱差 %+.0f ± %.0f  胜 %d/%d' % (
            st.mean(me), st.mean(op), st.mean(d), st.stdev(d) / len(d) ** 0.5,
            sum(1 for x in d if x > 0), len(d)))


if __name__ == '__main__':
    main()
