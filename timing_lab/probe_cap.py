# (1) 干净计时(process_time = CPU 时间, 不受同机 17 个搜索进程调度干扰)
# (2) 10 单上限审计: 本步 PLACE 了延卖品, 返回的 market 里是否真有 量>=仓存+入仓 的该品卖单
import os, sys, json, glob, time, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[:3]
CASES = [('parent vN22a', 'vN22a.py', {}),
         ('V1 vN26a', 'vN26a.py', {'hold_sell': 'STRAWBERRY:17,TOMATO:21,EGG:21'})]
for label, ag, kn in CASES:
    cpu = []; wall = []
    ok = short = miss = 0
    full10 = 0
    for tp in TAPES:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(os.path.join(DEV, ag), 'c'); a._P.update(kn)
        b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
        g = kagsim.Game(json.load(open(tp))['seed'])
        for _ in range(719):
            ob = g.observe(0)
            c0 = time.process_time(); w0 = time.perf_counter()
            A = a.agent(ob)
            cpu.append(time.process_time() - c0); wall.append(time.perf_counter() - w0)
            pl = collections.Counter()
            for o in [A['farmer']] + list(A['hands']):
                if o and o[0] == 'PLACE' and len(o) >= 3 and o[1] in ('STRAWBERRY', 'TOMATO', 'EGG'): pl[o[1]] += int(o[2])
            if pl:
                mk = A['market'][:10]
                if len(mk) >= 10: full10 += 1
                for it, q in pl.items():
                    want = (ob['private']['shed'] or {}).get(it, 0) + q
                    got = max([o[2] for o in mk if o and o[0] == 'SELL' and o[1] == it] or [0])
                    if got >= want: ok += 1
                    elif got > 0: short += 1
                    else: miss += 1
            g.step(A, b.agent(g.observe(1)))
    n = len(cpu)
    print('%-14s n=%d  CPU mean=%.3fms p99=%.3fms max=%.3fms | wall mean=%.3fms max=%.3fms'
          % (label, n, 1000 * st.mean(cpu), 1000 * sorted(cpu)[int(0.99 * n)], 1000 * max(cpu),
             1000 * st.mean(wall), 1000 * max(wall)))
    if ok + short + miss:
        print('   10 单上限审计: 卖单足额 %d / 不足 %d / 完全缺 %d ; 其中 market 已满 10 条的步数 %d' % (ok, short, miss, full10))
