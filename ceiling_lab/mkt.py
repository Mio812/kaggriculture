"""Market model for kaggriculture: price curve + town drain + absorption curves.
Facts transcribed from /home/mio/kaggriculture/kaggriculture.py (MARKET_PARAMS L41-51,
market_price L192-206, _town_consume L728-749, _end_of_day shop unlock L885-891)."""
import math

I0 = 10000
FLOOR = 1
HINGE_GAIN = 8.0
MP = {
 "WHEAT":      {"base":  25, "T": 400, "bf": "sqrt",   "bt": 0.80, "af": "log",    "at": 0.20},
 "CARROT":     {"base":  35, "T": 450, "bf": "hinge",  "bt": 1.00, "af": "sqrt",   "at": 0.70},
 "TOMATO":     {"base":  60, "T": 200, "bf": "hinge",  "bt": 0.40, "af": "sqrt",   "at": 0.60},
 "STRAWBERRY": {"base": 120, "T": 100, "bf": "sqrt",   "bt": 0.70, "af": "linear", "at": 1.60},
 "MELON":      {"base": 250, "T": 300, "bf": "log",    "bt": 0.20, "af": "sq",     "at": 3.60},
 "EGG":        {"base":  50, "T": 332, "bf": "hinge",  "bt": 0.40, "af": "log",    "at": 0.20},
 "MILK":       {"base": 160, "T": 122, "bf": "sqrt",   "bt": 0.60, "af": "linear", "at": 1.60},
 "WOOL":       {"base": 200, "T": 105, "bf": "log",    "bt": 0.20, "af": "sq",     "at": 3.20},
 "FERTILIZER": {"base": 100, "T": 200, "bf": "linear", "bt": 0.40, "af": "linear", "at": 0.40},
}
ITEMS = list(MP)


def _shape(f, x, T=None):
    x = max(0.0, x)
    if f == "linear": return x
    if f == "sq":     return x * x
    if f == "sqrt":   return math.sqrt(x)
    if f == "log":    return math.log(1.0 + x)
    if f == "log10":  return math.log10(1.0 + x)
    if f == "hinge":
        if not T or T <= 0: return x
        u = x / T
        return u + HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x


def price(item, inv):
    p = MP[item]; base = p["base"]; T = p["T"]
    if inv < I0:
        amp = p["bt"] * base / _shape(p["bf"], T, T)
        v = base + amp * _shape(p["bf"], I0 - inv, T)
    else:
        amp = p["at"] * base / _shape(p["af"], T, T)
        v = base - amp * _shape(p["af"], inv - I0, T)
    return max(FLOOR, int(round(v)))


# ---------------- town drain ------------------------------------------------
SHOPS = {
 "BAKERY": ["EGG", "WHEAT"], "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
 "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"], "YARN_STORE": ["WOOL"],
 "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"], "PET_CAFE": ["CARROT"],
 "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
 "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}
CENTER = [i for i in ITEMS if i != "FERTILIZER"]

# expected drain per shop INSTANCE per day (6 ticks/day; single-product shops x2)
EXP_SHOP = {i: 0.0 for i in ITEMS}
for _s, _pr in SHOPS.items():
    _m = 2 if len(_pr) == 1 else 1
    for _it in _pr:
        EXP_SHOP[_it] += _m * 6.0 / len(SHOPS)

# shops unlock at END of days 2,5,8,11,14,17,20,23 -> active from the next day.
# instances live on day d = #{unlock nights n in {2,5,...} with n < d} = min(8, d//3)
INST = [min(8, d // 3) for d in range(30)]


def daily_drain(day):
    d = {i: EXP_SHOP[i] * INST[day] for i in ITEMS}
    for i in CENTER:
        d[i] += 1.0
    return d


DRAIN_BY_DAY = [daily_drain(d) for d in range(30)]
CUM_DRAIN = {i: sum(DRAIN_BY_DAY[d][i] for d in range(30)) for i in ITEMS}


# ---------------- absorption curves -----------------------------------------
def mr_dump_at_end(item, q):
    """Marginal revenue of the q-th unit (1-indexed) if ALL sales happen at the
    very last step, after the whole season's drain has run. Upper bound on price."""
    return price(item, I0 - CUM_DRAIN[item] + (q - 1))


def rev_dump_at_end(item, Q, sellers=1):
    """Revenue for ONE seller who sells Q units at the end, when `sellers`
    symmetric sellers each sell Q into the same shared inventory."""
    inv = I0 - CUM_DRAIN[item]
    rev = 0.0
    for k in range(Q):
        for s in range(sellers):
            p = price(item, inv)
            if s == 0:
                rev += p
            if p > FLOOR:
                inv += 1
    return rev


def sell_path(item, per_day, sellers=1):
    """Sell `per_day[d]` units per seller on day d (after that day's drain).
    Returns (revenue for one seller, list of realised avg price per day)."""
    inv = float(I0)
    rev = 0.0
    prices = []
    for d in range(30):
        inv -= DRAIN_BY_DAY[d][item]
        n = int(round(per_day[d]))
        got = 0.0
        cnt = 0
        for k in range(n):
            for s in range(sellers):
                p = price(item, inv)
                if s == 0:
                    got += p; cnt += 1
                if p > FLOOR:
                    inv += 1
        rev += got
        prices.append(got / cnt if cnt else price(item, inv))
    return rev, prices


def rev_uniform(item, Q, sellers=1, first_day=8, last_day=29):
    nd = last_day - first_day + 1
    pd = [0.0] * 30
    for d in range(first_day, last_day + 1):
        pd[d] = Q / nd
    return sell_path(item, pd, sellers)[0]


if __name__ == "__main__":
    print("shop instance-days over the season:", sum(INST))
    hdr = (f"{'item':12s} {'base':>5s} {'T':>5s} {'/inst/day':>9s} {'drain30':>8s} "
           f"{'P@drained':>9s}")
    print(hdr); print("-" * len(hdr))
    for i in ITEMS:
        print(f"{i:12s} {MP[i]['base']:5d} {MP[i]['T']:5d} {EXP_SHOP[i]:9.3f} "
              f"{CUM_DRAIN[i]:8.1f} {price(i, I0 - CUM_DRAIN[i]):9d}")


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
