"""Production lines, all verified against the engine by verify_lines.py.

unit-hours = ACTIONS + MOVES.  1 action = 1 hour for one unit.
MOVES = one step between adjacent worked tiles = one per tile-visit (a unit working a
contiguous cluster walks 1 tile between jobs).  The walk OUT from the shed at the start
of the day and the (optional) walk back are charged once per unit-day as `LOGI`, not
per line.  Selling costs no unit-hours (market orders are a separate channel), and the
end-of-day auto-drop puts every backpack into the shed for free (cap 100).
"""

# name: (tile_days, actions, visits, out{}, inp{}, seed_cost, cycle_len_days, last_plant_day)
LINES = {
 # ---- one-shot crops -------------------------------------------------------
 "WHEAT":     dict(td=4,  act=6,  vis=4,  out={"WHEAT": 4},      inp={},                  cash=10,  cyc=4,  last=25),
 "WHEAT_f":   dict(td=4,  act=7,  vis=4,  out={"WHEAT": 6},      inp={"FERTILIZER": 1},   cash=10,  cyc=4,  last=25),
 "CARROT":    dict(td=3,  act=5,  vis=3,  out={"CARROT": 3},     inp={},                  cash=20,  cyc=3,  last=26),
 "CARROT_f":  dict(td=3,  act=6,  vis=3,  out={"CARROT": 4},     inp={"FERTILIZER": 1},   cash=20,  cyc=3,  last=26),
 "MELON":     dict(td=10, act=10, vis=8,  out={"MELON": 6},      inp={},                  cash=80,  cyc=10, last=19),
 "MELON_f":   dict(td=10, act=9,  vis=7,  out={"MELON": 6},      inp={"FERTILIZER": 1},   cash=80,  cyc=10, last=19),
 # ---- ongoing crops --------------------------------------------------------
 "TOMATO":    dict(td=11, act=9,  vis=8,  out={"TOMATO": 4},     inp={},                  cash=50,  cyc=11, last=18),
 "TOMATO_f":  dict(td=11, act=13, vis=9,  out={"TOMATO": 8},     inp={"FERTILIZER": 2},   cash=50,  cyc=11, last=18),
 "STRAW":     dict(td=16, act=10, vis=9,  out={"STRAWBERRY": 4}, inp={},                  cash=100, cyc=16, last=13),
 "STRAW_f":   dict(td=16, act=14, vis=11, out={"STRAWBERRY": 8}, inp={"FERTILIZER": 2},   cash=100, cyc=16, last=13),
}
for _k, _v in LINES.items():
    _v["h"] = _v["act"] + _v["vis"]

# ---- animals: one ANIMAL-DAY in steady state -------------------------------
# FEED + CARE + COLLECT_FERTILIZER + amortised HARVEST + 1 move
ANIMAL_DAY = {
 "GOOSE_care":   dict(td=1, h=1+1+1+0.5+1,      out={"EGG": 2.0,   "FERTILIZER": 1}, inp={"WHEAT": 1}),
 "GOOSE_plain":  dict(td=1, h=1+0+1+0.25+1,     out={"EGG": 1.0,   "FERTILIZER": 1}, inp={"WHEAT": 1}),
 "COW_care":     dict(td=1, h=1+1+1+0.25+1,     out={"MILK": 1.5,  "FERTILIZER": 1}, inp={"WHEAT": 1}),
 "COW_plain":    dict(td=1, h=1+0+1+0.17+1,     out={"MILK": 0.5,  "FERTILIZER": 1}, inp={"WHEAT": 1}),
 "SHEEP_care":   dict(td=1, h=1+1+1+0.33+1,     out={"WOOL": 4/3,  "FERTILIZER": 1}, inp={"WHEAT": 1}),
 "SHEEP_plain":  dict(td=1, h=1+0+1+0.11+1,     out={"WOOL": 1/3,  "FERTILIZER": 1}, inp={"WHEAT": 1}),
}
ANIMAL_COST = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
ANIMAL_FIRST = {"GOOSE": 4, "COW": 8, "SHEEP": 6}   # first_yield_day (age)


def fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def wage_total(k, days=30):
    """Total wages for hiring k hands every day for `days` days."""
    return days * sum(fib(n) for n in range(k))


def marginal_wage(k, days=30):
    """Season cost of the k-th hand (1-indexed)."""
    return days * fib(k - 1)


def labour_hours(k, logi=4.0, hire_hour=0):
    """Total productive unit-hours over the season.
    farmer: 24 h/day for days 0..28, 23 h on day 29 (last actionable step is 718).
    hand:   23 h/day (hired at hour 0 of the day, acts hours 1..23), 22 h on day 29.
    logi:   per-unit-day walk-out / shed-trip overhead removed off the top."""
    farmer = 24 * 29 + 23
    hands = k * (23 * 29 + 22)
    overhead = logi * (1 + k) * 30
    return farmer + hands - overhead


def line_hours_per_unit(name):
    L = LINES[name]
    tot = sum(L["out"].values())
    return L["h"] / tot


if __name__ == "__main__":
    print("marginal wage curve (season cost of the k-th hand, and $/unit-hour it adds)")
    print(f"{'k':>3s} {'fib(k-1)/day':>12s} {'season $':>10s} {'unit-h added':>12s} {'$/unit-h':>9s} {'cum wage':>9s}")
    for k in range(1, 21):
        uh = 23 * 29 + 22
        mw = marginal_wage(k)
        print(f"{k:3d} {fib(k-1):12d} {mw:10d} {uh:12d} {mw/uh:9.2f} {wage_total(k):9d}")
