"""Run / report the tightened daily LP."""
import sys, time
import numpy as np
import mkt, absorb, lines as LN, daily_lp as DL

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}


def daily(it, q):
    w = absorb.profile(it)
    return [q * w[d] for d in range(30)]


def report(S, title, opp_daily=None):
    x, idx, days, lines, ANI, CL = S['x'], S['idx'], S['days'], S['lines'], S['ANI'], S['CL']
    nt = None
    money = S['money']
    print(f"\n=== {title} ===")
    print(f"  END MONEY ${money:,.0f}  (true revenue ${S['true_rev']:,.0f} - costs "
          f"${S['costs']:,.0f} + 3000)   LP-internal ${-S['res'].fun + 3000:,.0f}"
          f"   damage to opp ${S['true_damage']:,.0f}")
    print(f"  solve {S['secs']:.2f}s ({S['nvar']} vars, {S['nrow']} rows)")
    plants = {L: [x[idx[('n', L)][0] + di] for di in range(len(days))] for L in lines}
    ani = {A: [x[idx[('m', A)][0] + di] for di in range(len(days))] for A in ANI}
    k = [x[idx['k'][0] + di] for di in range(len(days))]
    land = [[x[idx['land'][0] + di * 3 + q] for q in range(3)] for di in range(len(days))]
    sells = {it: [sum(x[idx[('sell', it)][0] + di * nt:
                      idx[('sell', it)][0] + di * nt + nt]) for di in range(len(days))]
             for it in mkt.ITEMS}
    stock = {it: [x[idx[('stock', it)][0] + di] for di in range(len(days))]
             for it in mkt.ITEMS}
    buys = {it: [x[idx[('buy', it)][0] + di] for di in range(len(days))]
            for it in ('WHEAT', 'FERTILIZER')}
    print("  lines (cycles started, by day):")
    for L in lines:
        tot = sum(plants[L])
        if tot < 0.5:
            continue
        s = ' '.join(f"d{days[di]}:{v:.0f}" for di, v in enumerate(plants[L]) if v >= 0.5)
        print(f"    {L:10s} total {tot:6.1f}   {s}")
    for A in ANI:
        tot = sum(ani[A])
        if tot < 0.5:
            continue
        s = ' '.join(f"d{days[di]}:{v:.1f}" for di, v in enumerate(ani[A]) if v >= 0.05)
        print(f"    {A:10s} total {tot:6.1f}   {s}")
    print("    land      " + ' '.join(f"NE/SW/SE d{days[di]}:{['%.1f'%v for v in land[di]]}"
                                      for di in range(len(days)) if sum(land[di]) > 0.05))
    print("  hands/day : " + ' '.join(f"{v:.0f}" for v in k))
    print(f"  wages ${sum(LN.fib(j) * x[idx['w'][0] + di * 18 + j] for di in range(len(days)) for j in range(18)):,.0f}")
    print(f"  {'item':12s} {'sold':>7s} {'bought':>7s} {'revenue':>10s} {'$/u':>6s}  daily sells")
    tot_u = tot_r = 0
    for it in mkt.ITEMS:
        q = sum(sells[it])
        if q < 1 and sum(buys.get(it, [0])) < 1:
            continue
        rev = 0.0
        a_s = idx[('sell', it)][0]
        for di, d in enumerate(days):
            for m in range(nt):
                rev += x[a_s + di * nt + m] * 0
        tot_u += q; tot_r += rev
        s = ' '.join(f"d{days[di]}:{v:.0f}" for di, v in enumerate(sells[it]) if v >= 1)
        print(f"  {it:12s} {q:7.0f} {sum(buys.get(it,[0])):7.0f} {rev:10,.0f} "
              f"{rev/max(q,1):6.1f}  {s[:110]}")
    print(f"  {'TOTAL':12s} {tot_u:7.0f} {'':7s} {tot_r:10,.0f} {tot_r/max(tot_u,1):6.1f}")
    peak = max(sum(stock[it][di] for it in mkt.ITEMS) for di in range(len(days)))
    print(f"  shed peak {peak:.0f}/100")
    return money, sells


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if mode in ('all', 'a'):
        for eff in (1.0, 0.87):
            S = DL.solve_daily(objective='own', eff=eff)
            report(S, f"(a) SOLO, daily LP, eff={eff}")
    if mode in ('all', 'b'):
        opp = {it: daily(it, q) for it, q in R5.items()}
        S = DL.solve_daily(opp_daily=opp, objective='own')
        report(S, "(c) vs r5, own-money objective, daily LP")
        S = DL.solve_daily(opp_daily=opp, objective='diff')
        report(S, "(c) vs r5, DIFF objective, daily LP")
