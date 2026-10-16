p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p).read()
old = """        od = (opp_daily or {}).get(it)
        dmg[it] = np.zeros(NDAY)
        if od:
            for t in range(NDAY):
                loss = 0.0
                for t2 in range(t, NDAY):
                    if od[t2] > 0:
                        inv = mkt.I0 + off[it][t2]
                        loss += od[t2] * (mkt.price(it, inv) - mkt.price(it, inv + 1))
                dmg[it][t] = max(0.0, loss)"""
new = """        od = (opp_daily or {}).get(it)
        # damage is CONCAVE in our volume: once we have pushed the price down, the next
        # unit hurts the opponent less.  Index it by cumulative tranche, like the price.
        dmg[it] = np.zeros((len(TR_W), NDAY))
        if od:
            for m in range(len(TR_W)):
                c0 = starts[m]
                for t in range(NDAY):
                    loss = 0.0
                    for t2 in range(t, NDAY):
                        if od[t2] > 0:
                            inv = mkt.I0 + off[it][t2] + c0
                            loss += od[t2] * (mkt.price(it, inv) - mkt.price(it, inv + 1))
                    dmg[it][m, t] = max(0.0, loss)"""
assert old in s
s = s.replace(old, new)
s = s.replace(
    "            c[a + m * ND + di] = -(P[it][m, t] + (DMG[it][t] if objective == \"diff\" else 0))",
    "            c[a + m * ND + di] = -(P[it][m, t]\n"
    "                                   + (DMG[it][m, t] if objective == \"diff\" else 0))")
s = s.replace(
    "            c[a + di] = mkt.price(it, mkt.I0 + off[it][t] - 1) + (\n"
    "                DMG[it][t] if objective == \"diff\" else 0.0)",
    "            c[a + di] = mkt.price(it, mkt.I0 + off[it][t] - 1) + (\n"
    "                DMG[it][0, t] if objective == \"diff\" else 0.0)")
open(p, 'w').write(s)
print('patched: damage tranched by cumulative volume')
