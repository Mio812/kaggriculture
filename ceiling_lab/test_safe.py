import time
import daily_lp as DL, plan_from_lp as PF

opp = PF.default_opp()
ST = dict(animals=[('COW', 0)] * 2 + [('COW', 3)] * 2 + [('COW', 5), ('COW', 7),
                                                         ('SHEEP', 0), ('SHEEP', 2),
                                                         ('SHEEP', 5), ('SHEEP', 8),
                                                         ('GOOSE', 6), ('GOOSE', 8)],
          plants=[('STRAW_f', 4)] * 12 + [('STRAW_f', 9)] * 8 + [('MELON', 5)] * 10 +
                 [('WHEAT_f', 10)] * 12,
          tiles=100, land_bought=3)
kw = dict(opp_daily=opp, objective='diff', start_day=12, cash0=16000.0, tiles0=100,
          start_stock={'WHEAT': 20, 'FERTILIZER': 12, 'STRAWBERRY': 4, 'MILK': 4},
          start_state=ST)
t = time.time()
S = DL.solve_daily(safe=True, **kw)
print('safe: ok=%s  %.3fs  money=%s  relaxed=%s' %
      (S['ok'], time.time() - t,
       ('$%.0f' % S['money']) if 'money' in S else 'n/a', S.get('relaxed')))
S2 = DL.solve_daily(objective='own')
print('strict solo unchanged: $%.0f  relaxed=%s' % (S2['money'], S2.get('relaxed')))
ts = []
for _ in range(6):
    t = time.time(); DL.solve_daily(safe=True, **kw); ts.append(time.time() - t)
print('warm safe replan: %.3fs mean, %.3fs min' % (sum(ts) / len(ts), min(ts)))
