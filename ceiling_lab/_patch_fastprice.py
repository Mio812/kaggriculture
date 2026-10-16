p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/mkt.py'
s = open(p).read()
if 'def price_arr' not in s:
    s += '''

# ---------------- vectorised price (identical output to price(), verified) --------- #
import numpy as _np


def _shape_arr(f, x, T=None):
    x = _np.maximum(0.0, x)
    if f == "linear": return x
    if f == "sq":     return x * x
    if f == "sqrt":   return _np.sqrt(x)
    if f == "log":    return _np.log1p(x)
    if f == "log10":  return _np.log10(1.0 + x)
    if f == "hinge":
        if not T or T <= 0: return x
        u = x / T
        return u + HINGE_GAIN * _np.maximum(0.0, u - 1.0) ** 2
    return x


def price_arr(item, inv):
    """price() applied elementwise to a numpy array of inventories."""
    p = MP[item]; base = p["base"]; T = p["T"]
    inv = _np.asarray(inv, dtype=float)
    below = inv < I0
    out = _np.empty_like(inv)
    amp_b = p["bt"] * base / _shape(p["bf"], T, T)
    amp_a = p["at"] * base / _shape(p["af"], T, T)
    if below.any():
        out[below] = base + amp_b * _shape_arr(p["bf"], I0 - inv[below], T)
    na = ~below
    if na.any():
        out[na] = base - amp_a * _shape_arr(p["af"], inv[na] - I0, T)
    # python round() is banker's rounding; int(round(x)) matches numpy's rint
    out = _np.rint(out)
    return _np.maximum(FLOOR, out)
'''
    open(p, 'w').write(s)
    print('added mkt.price_arr')

p2 = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s2 = open(p2).read()
if '_PRICE_CACHE' not in s2:
    old = '''    P, dmg = {}, {}
    starts = np.concatenate([[0], np.cumsum(TR_W)[:-1]])
    for it in mkt.ITEMS:
        P[it] = np.zeros((len(TR_W), NDAY))
        for m, w in enumerate(TR_W):
            c0 = starts[m]
            for t in range(NDAY):
                base = mkt.I0 + off[it][t] + c0
                s = 0.0
                for j in range(int(w)):
                    s += mkt.price(it, base + j)
                P[it][m, t] = s / w'''
    new = '''    key = tuple(round(off[i][t], 3) for i in mkt.ITEMS for t in range(NDAY))
    hit = _PRICE_CACHE.get(key)
    if hit is not None:
        return hit
    P, dmg = {}, {}
    starts = np.concatenate([[0], np.cumsum(TR_W)[:-1]])
    for it in mkt.ITEMS:
        P[it] = np.zeros((len(TR_W), NDAY))
        offs = np.array(off[it], dtype=float)
        for m, w in enumerate(TR_W):
            c0 = starts[m]
            # inventories for every (day, unit-within-tranche) at once
            grid = (mkt.I0 + offs)[:, None] + c0 + np.arange(int(w))[None, :]
            P[it][m, :] = mkt.price_arr(it, grid).mean(axis=1)'''
    assert old in s2
    s2 = s2.replace(old, new)
    old2 = '''        od = (opp_daily or {}).get(it)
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
                    dmg[it][m, t] = max(0.0, loss)
    return P, dmg, starts'''
    new2 = '''        od = (opp_daily or {}).get(it)
        # damage is CONCAVE in our volume: once we have pushed the price down, the next
        # unit hurts the opponent less.  Index it by cumulative tranche, like the price.
        dmg[it] = np.zeros((len(TR_W), NDAY))
        if od:
            odv = np.array(od, dtype=float)
            for m in range(len(TR_W)):
                c0 = starts[m]
                inv = mkt.I0 + offs + c0
                step = mkt.price_arr(it, inv) - mkt.price_arr(it, inv + 1)
                per = odv * step
                dmg[it][m, :] = np.maximum(0.0, per[::-1].cumsum()[::-1])
    _PRICE_CACHE[key] = (P, dmg, starts)
    return P, dmg, starts'''
    assert old2 in s2
    s2 = s2.replace(old2, new2)
    s2 = s2.replace('def tranche_prices(off, opp_daily=None):',
                    '_PRICE_CACHE = {}\n\n\ndef tranche_prices(off, opp_daily=None):')
    open(p2, 'w').write(s2)
    print('vectorised + cached tranche_prices')
else:
    print('already')
