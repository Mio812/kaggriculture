# P2: 市场表截断探针. 只读 —— 不改 agent, 只看它返回的 market 列表.
# 关键: 雇工意图可以从观测重算(与源码 450-456 行同式), 于是「本该发的雇工单 − 实际出现在表里的雇工单」是可观测量.
#   want = max(min(hands_top, ceil(n_owned/3)+ceil(n_plots_m/5)+2), hands_min);  该小时意图雇工数 = want − hires_today
#   表满(len==10)时的缺口 = 被 [:10] 截掉;  表未满时的缺口 = 现金贪心那一步没给钱.
import os, sys, json, glob, collections, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
FIB = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181, 6765]


def sched(d, P):
    return P['hands_early'] if d < P['hands_mid_day'] else (P['hands_mid'] if d < 10 else (P['hands_late2'] if d >= P['hands_late_from'] else P['hands_late']))


def run(tape):
    os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'c')
    P = a._P
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(json.load(open(tape))['seed'])
    D = collections.defaultdict(lambda: collections.Counter())
    hands_noon = {}; hands_end = {}; want_end = {}; cash_h0 = {}
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]; pr = o['private']
        # 重算 want(与源码同式)
        nc = ns = ng = nst = nme = nwh = 0
        for row in me['tiles']:
            for c in row:
                if not isinstance(c, dict): continue
                an = c.get('animal')
                if an == 'COW': nc += 1
                elif an == 'SHEEP': ns += 1
                elif an == 'GOOSE': ng += 1
                elif c.get('kind') == 'PLANT':
                    cr = c.get('crop')
                    if cr == 'STRAWBERRY': nst += 1
                    elif cr == 'MELON': nme += 1
                    elif cr == 'WHEAT': nwh += 1
        shed = pr.get('shed') or {}; invs = pr.get('inventories') or []
        n_owned = (nc + shed.get('COW', 0) + sum(i.get('COW', 0) for i in invs)
                   + ns + shed.get('SHEEP', 0) + sum(i.get('SHEEP', 0) for i in invs)
                   + ng + shed.get('GOOSE', 0) + sum(i.get('GOOSE', 0) for i in invs))
        n_plots_m = nst + nme + nwh + sum((pr.get('seeds') or {}).values())
        need = -(-n_owned // 3) + -(-n_plots_m // P['hands_late_k']) + 2
        top = sched(d, P)
        want = int(max(min(top, need), P['hands_min_early'] if d < 10 else P['hands_min_late']))
        if d == 0 and h == 0: want = int(P['hands_early'])
        hired = me.get('hires_today', 0)
        intent = max(0, want - hired)
        if h == 0: cash_h0[d] = me['money']
        act = a.agent(o)
        mk = act.get('market') or []
        ops = collections.Counter(x[0] for x in mk)
        emitted = ops.get('HIRE', 0)
        gap = max(0, intent - emitted)
        c = D[d]
        c['hours'] += 1
        c['len_sum'] += len(mk); c['len10'] += (1 if len(mk) >= 10 else 0)
        c['sell_sum'] += ops.get('SELL', 0); c['hire_sum'] += emitted
        c['buy_sum'] += sum(v for k, v in ops.items() if k.startswith('BUY'))
        c['intent_sum'] += intent
        if gap:
            c['gap_trunc' if len(mk) >= 10 else 'gap_cash'] += gap
            c['gap_h'] += 1
        if len(mk) >= 10 and intent > 0 and emitted == 0: c['hire_fully_dropped_h'] += 1
        # 真正的代价不是「日末少几个工」而是「上午少几个工-小时」: 逐小时记 want − 实到
        c['short_uh'] += max(0, want - len(me['hands']))
        if len(me['hands']) >= want and 'fill_h' not in c: c['fill_h'] = h
        if h == 12: hands_noon[d] = len(me['hands'])
        if h == 23:
            hands_end[d] = len(me['hands']); want_end[d] = want
            if 'fill_h' not in c: c['fill_h'] = 24   # 全天没到 want
        g.step(act, b.agent(g.observe(1)))
    tl = g.telemetry(0)
    return {'D': {k: dict(v) for k, v in D.items()}, 'noon': hands_noon, 'end': hands_end, 'want': want_end,
            'cash0': cash_h0, 'refused_hire': tl['refused_hire'], 'hire_paid': tl['hire_paid'],
            'money': g.observe(0)['farms'][0]['money'], 'P': {'hands': [sched(d, P) for d in range(30)]}}


R = [run(tp) for tp in TAPES]
m = lambda d, k: st.mean(r['D'].get(d, {}).get(k, 0) for r in R)
print('P2 市场表截断 — vN22a, %d 条带, 席 0 (每格 = 12 局均值)' % len(R))
print('%-4s %6s %7s %7s %7s %7s | %7s %8s %8s %8s | %6s %6s %6s %9s' % (
    '日', '表长均', '满表h', '卖单/h', '雇单/h', '买单/h', '意图雇工', '缺口(截断)', '缺口(现金)', '满员时', '缺工-小时', '日末工', 'want', 'h0现金'))
tot = collections.Counter()
for d in range(30):
    hrs = m(d, 'hours')
    if hrs < 1: continue
    for k in ('len10', 'intent_sum', 'gap_trunc', 'gap_cash', 'hire_fully_dropped_h', 'hire_sum', 'short_uh'): tot[k] += m(d, k)
    print('%-4d %6.2f %7.1f %7.2f %7.2f %7.2f | %8.1f %8.1f %8.1f %8.1f | %6.1f %6.1f %6.1f %9.0f' % (
        d, m(d, 'len_sum') / hrs, m(d, 'len10'), m(d, 'sell_sum') / hrs, m(d, 'hire_sum') / hrs, m(d, 'buy_sum') / hrs,
        m(d, 'intent_sum'), m(d, 'gap_trunc'), m(d, 'gap_cash'), m(d, 'fill_h'),
        m(d, 'short_uh'), st.mean(r['end'].get(d, 0) for r in R),
        st.mean(r['want'].get(d, 0) for r in R), st.mean(r['cash0'].get(d, 0) for r in R)))
print()
print('全局: 满表小时 %.1f/局 (%.1f%% 的 720 小时) | 意图雇工单 %.0f | 缺口(截断) %.1f | 缺口(现金) %.1f | 整单丢的小时 %.1f' % (
    tot['len10'], 100 * tot['len10'] / 720.0, tot['intent_sum'], tot['gap_trunc'], tot['gap_cash'], tot['hire_fully_dropped_h']))
lost = st.mean(sum(max(0, r['want'].get(d, 0) - r['end'].get(d, 0)) for d in range(30)) for r in R)
print('工-日缺额(日末实到 vs want)= %.2f 工-日/局 | 缺工-小时合计 = %.1f 单位-小时/局 (占 ~7250 的 %.2f%%) | 引擎 refused_hire = %.1f | hire_paid $%.0f | 我方钱 %.0f' % (
    lost, tot['short_uh'], 100 * tot['short_uh'] / 7250.0, st.mean(r['refused_hire'] for r in R), st.mean(r['hire_paid'] for r in R), st.mean(r['money'] for r in R)))
