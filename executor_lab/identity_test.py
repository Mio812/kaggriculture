# 恒等测试: vN30a(sched_mode=0) 必须与 vN22a 逐步逐动作相同.
# 做法: 同一 seed 起两局 kagsim, 两局各自加载自己的一份候选/参照与对手(模块态才不会串), 逐步比对返回的动作 dict.
import os, sys, json, time, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
ME = os.environ.get('ID_ME', 'vN30a.py')
REF = os.environ.get('ID_REF', 'vN22a.py')
OPP = os.environ.get('ID_OPP', 'v_pk58.py')
KNOBS = json.loads(os.environ.get('ID_KNOBS', '{}'))
SEEDS = [int(s) for s in os.environ.get('ID_SEEDS', '1510000,1520000,1530000').split(',')]
NSTEP = int(os.environ.get('ID_STEPS', '719'))


def norm(a):
    # 动作 dict 里的 market 是 list of dict/list; 统一成可比较的 json 串
    return json.dumps(a, sort_keys=True, default=str)


def run(seed, seat):
    a = GA.load_agent(os.path.join(DEV, ME), 'me'); a._P.update(KNOBS)
    b = GA.load_agent(os.path.join(DEV, REF), 'ref')
    o1 = GA.load_agent(os.path.join(DEV, OPP), 'o1')
    o2 = GA.load_agent(os.path.join(DEV, OPP), 'o2')
    g1 = kagsim.Game(seed); g2 = kagsim.Game(seed)
    tme = []; tref = []
    first_bad = None
    for i in range(NSTEP):
        ob1 = g1.observe(seat); ob2 = g2.observe(seat)
        t0 = time.perf_counter(); A = a.agent(ob1); t1 = time.perf_counter()
        B = b.agent(ob2); t2 = time.perf_counter()
        tme.append(t1 - t0); tref.append(t2 - t1)
        if first_bad is None and norm(A) != norm(B):
            first_bad = (i, i // 24, i % 24, norm(A)[:400], norm(B)[:400])
        oa = o1.agent(g1.observe(1 - seat)); ob = o2.agent(g2.observe(1 - seat))
        if seat == 0:
            g1.step(A, oa); g2.step(B, ob)
        else:
            g1.step(oa, A); g2.step(ob, B)
    f1 = g1.observe(seat)['farms']; f2 = g2.observe(seat)['farms']
    return {'seed': seed, 'seat': seat, 'first_bad': first_bad,
            'money_me': f1[seat]['money'], 'money_ref': f2[seat]['money'],
            'opp_me': f1[1 - seat]['money'], 'opp_ref': f2[1 - seat]['money'],
            't_me': tme, 't_ref': tref}


def main():
    print('ME=%s KNOBS=%s REF=%s OPP=%s steps=%d' % (ME, KNOBS, REF, OPP, NSTEP))
    allt = []; allr = []; npass = 0; ntot = 0
    for seed in SEEDS:
        for seat in (0, 1):
            r = run(seed, seat); ntot += 1
            ok = (r['first_bad'] is None) and (abs(r['money_me'] - r['money_ref']) < 1e-9)
            if ok: npass += 1
            allt += r['t_me']; allr += r['t_ref']
            print('seed %d seat %d : %s  money me=%.1f ref=%.1f (opp %.1f/%.1f)  agent() mean=%.2fms p99=%.2fms max=%.2fms' % (
                seed, seat, 'PASS' if ok else 'FAIL', r['money_me'], r['money_ref'], r['opp_me'], r['opp_ref'],
                1000 * st.mean(r['t_me']), 1000 * sorted(r['t_me'])[int(0.99 * len(r['t_me']))], 1000 * max(r['t_me'])))
            if r['first_bad'] is not None:
                i, d, h, A, B = r['first_bad']
                print('   首个分歧 step=%d (d%d h%d)\n     me =%s\n     ref=%s' % (i, d, h, A, B))
    print('IDENTITY %d/%d  |  agent() me mean=%.2fms ref mean=%.2fms  me p99=%.2fms me max=%.2fms' % (
        npass, ntot, 1000 * st.mean(allt), 1000 * st.mean(allr), 1000 * sorted(allt)[int(0.99 * len(allt))], 1000 * max(allt)))


main()
