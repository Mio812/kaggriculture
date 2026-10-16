# P1: 行走份额分解. 只读 —— 不改 agent, 只看它返回的动作 dict 与观测里的单位坐标.
# 每个「单位-小时」分类为 ACT(哪种动作) / MOVE / PASS; MOVE 归给该单位下一次 ACT 的种类(= 这趟路的目的),
# 记录趟长(连续 MOVE 小时数)与落脚点是否在仓格. 单位身份按下标(日界引擎把 n_units 清回 1, 故跨日不续接).
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
TAPES = [t for t in TAPES if '105472346' in t or '105480369' in t]
ARMS = [('vN22a', 'vN22a.py', None), ('r5s4', 'v_r5s4pkg.py', None)]
if len(sys.argv) > 1:
    ARMS = [('vN22a', 'vN22a.py', None)] + [(a_.split('|')[0], 'vN30a.py', json.loads(a_.split('|')[1])) for a_ in sys.argv[1:]]


def run(f, tape, kn=None):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, f), 'c')
    if kn: a._P.update(kn)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    unit_h = collections.Counter()        # 'ACT:<kind>' / 'MOVE:<target kind>' / 'PASS' / 'MOVE:UNRESOLVED'
    trips = collections.defaultdict(list)  # target kind -> [趟长(小时)]
    shed_trips = collections.defaultdict(list)   # 落脚在仓格的趟: target kind -> [趟长]
    pending = {}                          # ui -> 已累积的 MOVE 小时数
    hands_noon = {}; hands_day = collections.Counter()
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]
        pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
        if h == 0: pending = {}           # 日界: 引擎把单位清回 1 并送回中心, 旧趟作废
        if h == 12: hands_noon[d] = len(me['hands'])
        hands_day[d] = max(hands_day[d], len(me['hands']))
        act = a.agent(o)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        for ui, u in enumerate(ops):
            if not u:
                unit_h['PASS'] += 1; pending.pop(ui, None); continue
            k = u[0]
            if k in MOVES:
                pending[ui] = pending.get(ui, 0) + 1
            elif k == 'PASS':
                n = pending.pop(ui, 0)
                unit_h['PASS'] += 1
                if n: unit_h['MOVE:ABORTED'] += n; trips['ABORTED'].append(n)
            else:
                n = pending.pop(ui, 0)
                unit_h['ACT:' + k] += 1
                if n:
                    unit_h['MOVE:' + k] += n
                    trips[k].append(n)
                    if ui < len(pos) and pos[ui] in SHED: shed_trips[k].append(n)
                else:
                    trips[k].append(0)
                    if ui < len(pos) and pos[ui] in SHED: shed_trips[k].append(0)
        g.step(act, b.agent(g.observe(1)))
    # 日末未结的趟
    for ui, n in pending.items():
        unit_h['MOVE:UNRESOLVED'] += n
    tl = g.telemetry(0)
    return {'uh': unit_h, 'trips': {k: v for k, v in trips.items()}, 'shed': {k: v for k, v in shed_trips.items()},
            'hands_noon': hands_noon, 'hands_day': dict(hands_day), 'hire_paid': tl['hire_paid'],
            'money': g.observe(0)['farms'][0]['money']}


R = {}
for lb, f, kn in ARMS:
    R[lb] = [run(f, tp, kn) for tp in TAPES]

ALLK = set()
for lb, _, _k in ARMS:
    for r in R[lb]: ALLK |= set(r['uh'])


def agg(lb, k):
    return sum(r['uh'].get(k, 0) for r in R[lb]) / len(R[lb])


print('== (i) 单位-小时份额 (2 条带均值, 每局) ==')
tots = {lb: sum(agg(lb, k) for k in ALLK) for lb, _, _k in ARMS}
LBS = [lb for lb, _, _k in ARMS]
print('%-24s %s' % ('类别', ' '.join('%12s' % l[:12] for l in LBS)))
rows = sorted(ALLK, key=lambda k: -sum(agg(l, k) for l in LBS))
for k in rows:
    if sum(agg(l, k) for l in LBS) < 2: continue
    print('%-24s %s' % (k, ' '.join('%12.0f' % agg(l, k) for l in LBS)))
for lb, _, _k in ARMS:
    mv = sum(agg(lb, k) for k in ALLK if k.startswith('MOVE'))
    ac = sum(agg(lb, k) for k in ALLK if k.startswith('ACT'))
    ps = agg(lb, 'PASS')
    print('  %-14s 合计: 单位-小时 %.0f | MOVE %.0f (%.1f%%) ACT %.0f (%.1f%%) PASS %.0f (%.1f%%)  钱 %.0f' % (
        lb, tots[lb], mv, 100 * mv / tots[lb], ac, 100 * ac / tots[lb], ps, 100 * ps / tots[lb],
        st.mean(r['money'] for r in R[lb])))

sys.exit(0) if len(ARMS) > 2 else None
print()
print('== (ii) 每趟路长(小时), 按目的动作 ==')
print('%-22s %7s %7s %7s %7s | %7s %7s %7s %7s' % ('目的', 'N趟', '均', '中位', 'p90', 'N趟', '均', '中位', 'p90'))
kinds = sorted({k for lb, _, _k in ARMS for r in R[lb] for k in r['trips']},
               key=lambda k: -sum(len(r['trips'].get(k, [])) for lb, _, _k in ARMS for r in R[lb]))
for k in kinds:
    out = [k]
    for lb, _, _k in ARMS:
        v = [x for r in R[lb] for x in r['trips'].get(k, [])]
        n = len(v) / len(R[lb])
        if not v: out += [0, 0, 0, 0]; continue
        out += [n, st.mean(v), st.median(v), sorted(v)[int(0.9 * len(v)) - 1]]
    print('%-22s %7.0f %7.2f %7.1f %7.0f | %7.0f %7.2f %7.1f %7.0f' % tuple(out))

print()
print('== (iii) 落脚在仓格的趟(物流) ==')
for lb, _, _k in ARMS:
    tot_n = 0; tot_h = 0
    parts = []
    for k in sorted({kk for r in R[lb] for kk in r['shed']}):
        v = [x for r in R[lb] for x in r['shed'].get(k, [])]
        if not v: continue
        tot_n += len(v) / len(R[lb]); tot_h += sum(v) / len(R[lb])
        parts.append('%s %.0f趟/局 均%.2fh' % (k, len(v) / len(R[lb]), st.mean(v)))
    print('  %-7s 仓格趟 %.0f/局 = %.1f/天, 走路 %.0f 单位-小时/局 (%.1f%% 全部 MOVE): %s' % (
        lb, tot_n, tot_n / 30.0, tot_h,
        100 * tot_h / max(1e-9, sum(agg(lb, kk) for kk in ALLK if kk.startswith('MOVE'))), '; '.join(parts)))

print()
print('== (iv) 每日工数(正午) vs 设计时刻表 hands_top 7/9/11 ==')
sched = lambda d: 7 if d < 5 else (9 if d < 10 else 11)
print('%-8s %s' % ('日', ' '.join('%4d' % d for d in range(0, 30, 2))))
print('%-8s %s' % ('计划', ' '.join('%4d' % sched(d) for d in range(0, 30, 2))))
for lb, _, _k in ARMS:
    print('%-8s %s' % (lb, ' '.join('%4.1f' % st.mean(r['hands_noon'].get(d, 0) for r in R[lb]) for d in range(0, 30, 2))))
for lb, _, _k in ARMS:
    hd = st.mean(sum(r['hands_noon'].values()) for r in R[lb])
    hp = st.mean(r['hire_paid'] for r in R[lb])
    print('  %-7s 工-日合计(正午口径) %.0f | 峰值口径 %.0f | hire_paid $%.0f | $/工-日 %.1f' % (
        lb, hd, st.mean(sum(r['hands_day'].values()) for r in R[lb]), hp, hp / max(1e-9, hd)))
print('  计划时刻表工-日合计 = %d' % sum(sched(d) for d in range(30)))
