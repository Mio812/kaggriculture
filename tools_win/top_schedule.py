#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
top_schedule.py -- top-tier (rating>=2300) Kaggriculture replay audit.

Builds a "schedule table" (per-seat time-series at fixed day/hour checkpoints,
cumulative market activity, first-occurrence days) plus four mechanism audits
(sell cadence, fertilizer economy, care-bonus loss, idle land) from a batch of
fresh replay JSON files, grouped by the h100 family/cluster key from a census
file.

Read-only: never touches the replay files, never calls kaggle, only writes the
two deliverables (report .md + data .json) that are passed on the command line.

Usage:
    python top_schedule.py MINDATE [--data-dir DIR] [--census FILE]
                            [--out-report FILE] [--out-json FILE]

    MINDATE: YYYY-MM-DD. Only replay files whose mtime is on/after this local
    date are included (the "fresh batch" for this run). This makes the script
    rerunnable on later days without editing code.

Conventions established empirically from the replay data (see report):
  * steps[t]['observation'] is the state AFTER steps[t]['action'] has been
    applied (verified via a clean BUY_LAND unlock and a SELL money delta both
    landing in the SAME index as the action). obs['day']==t//24 and
    obs['hour']==t%24 hold exactly, so day/hour labels use the step index
    directly (t//24, t%24) -- this is also the convention the task brief
    states explicitly ("day = step//24, hour = step%24").
  * animal head-count is read as tile['animal'] regardless of whether the
    tile kind is PASTURE or COOP (COW/SHEEP observed in PASTURE; GOOSE not
    confirmed in the sampled file but the field is read the same way so any
    kind works).
  * BUY_LAND carries no direction argument; the purchased quadrant is
    inferred from the (day-level) growth of farms[seat]['unlocked_quadrants'].
"""
import argparse
import glob
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter, defaultdict

CHECKPOINT_DAYS = [3, 5, 7, 9, 12, 15, 18, 21, 24, 27, 29]
CHECKPOINT_HOUR = 12
CROPS = ["WHEAT", "STRAWBERRY", "MELON", "TOMATO", "CARROT"]
ANIMALS = ["COW", "SHEEP", "GOOSE"]
IDLE_DAY_RANGE = range(15, 30)  # d15..d29 inclusive
STRAWBERRY_NIGHT_AGES = {9, 11, 13, 15}
MOVE_TOKENS = {"NORTH", "SOUTH", "EAST", "WEST"}
QUADRANTS = ["NW", "NE", "SW", "SE"]

MOVE_HOUR = 23  # "night" snapshot used for all day-end tile audits


def default_paths():
    """Return (data_dir, census_file) picking whichever OS-style root exists."""
    candidates_data = [r"D:\kaggle\data\live_gold", "/mnt/d/kaggle/data/live_gold"]
    candidates_census = [
        r"D:\kaggle\data\census\top_family_20260903.json",
        "/mnt/d/kaggle/data/census/top_family_20260903.json",
    ]
    data_dir = next((p for p in candidates_data if os.path.isdir(p)), candidates_data[0])
    census = next((p for p in candidates_census if os.path.isfile(p)), candidates_census[0])
    return data_dir, census


def parse_mindate(s):
    y, m, d = (int(x) for x in s.split("-"))
    return time.mktime((y, m, d, 0, 0, 0, 0, 0, -1))


def find_fresh_files(data_dir, mindate_ts):
    """Only real replay files: basename is a bare numeric episode id
    (e.g. 105170990.json). Skips manifest/marker files that live in the same
    directory (built.json, built_top_*.json, ...) which are not replays and
    would crash the JSON-shape assumptions below."""
    out = []
    for f in glob.glob(os.path.join(data_dir, "*.json")):
        base = os.path.splitext(os.path.basename(f))[0]
        if not base.isdigit():
            continue
        try:
            mt = os.path.getmtime(f)
        except OSError:
            continue
        if mt >= mindate_ts:
            out.append(f)
    return sorted(out)


def all_actions(action_dict):
    """Flatten farmer + hands (unit-move/tile actions) into one list."""
    out = []
    fa = action_dict.get("farmer")
    if fa:
        out.append(fa)
    for h in action_dict.get("hands") or []:
        if h:
            out.append(h)
    return out


def aligned_units_and_subactions(farm, action_dict):
    """Return [(x, y), subaction_or_None] pairs, farmer first then hands, in
    the SAME order/length as farm['hands'] so index i's position matches
    action['hands'][i]'s sub-action. Needed to resolve which tile a HARVEST
    (or any positional action) touched."""
    positions = [tuple(farm.get("farmer") or (-1, -1))]
    positions += [tuple(p) for p in (farm.get("hands") or [])]
    subacts = [action_dict.get("farmer")]
    subacts += list(action_dict.get("hands") or [])
    n = min(len(positions), len(subacts))
    return list(zip(positions[:n], subacts[:n]))


def market_actions(action_dict):
    return [m for m in (action_dict.get("market") or []) if m]


def empty_schedule_point():
    return {
        "money": None,
        "cows": 0,
        "sheep": 0,
        "geese": 0,
        "hands": 0,
        "tiles": {c: 0 for c in CROPS},
        "weeds": 0,
        "empty": 0,
        "quadrants": [],
    }


def snapshot_farm(farm):
    pt = empty_schedule_point()
    pt["money"] = farm.get("money")
    pt["hands"] = len(farm.get("hands") or [])
    pt["quadrants"] = sorted(farm.get("unlocked_quadrants") or [])
    for row in farm["tiles"]:
        for c in row:
            if c is None or c == "LOCKED":
                if c is None:
                    pt["empty"] += 1
                continue
            kind = c.get("kind")
            if kind == "WEED":
                pt["weeds"] += 1
            elif kind == "PLANT":
                crop = c.get("crop")
                if crop in pt["tiles"]:
                    pt["tiles"][crop] += 1
            elif kind in ("PASTURE", "COOP"):
                a = c.get("animal")
                if a == "COW":
                    pt["cows"] += 1
                elif a == "SHEEP":
                    pt["sheep"] += 1
                elif a == "GOOSE":
                    pt["geese"] += 1
    return pt


def new_seat_state():
    return {
        "sales": defaultdict(lambda: {"units": 0, "revenue": 0.0}),
        "buys_product": defaultdict(int),
        "buys_seed": defaultdict(int),
        "buys_animal": defaultdict(int),
        "hires_by_day": defaultdict(int),
        "first_day": {
            "buy_cow": None, "buy_sheep": None, "buy_goose": None,
            "hire": None,
            "buy_land_NE": None, "buy_land_SW": None, "buy_land_SE": None,
        },
        "schedule": {},
        # audit (a)
        "sell_hour_units": defaultdict(lambda: defaultdict(int)),  # hour -> product -> units
        "sell_hour_orders": defaultdict(int),
        "drop_count": 0,
        "pickup_count": 0,
        "move_count": 0,
        # audit (b)
        "fertilize_count": 0,
        "collect_fertilizer_count": 0,
        "strawberry_night_checks": 0,
        "strawberry_watered_ok": 0,
        "strawberry_fert_ok": 0,
        "strawberry_both_ok": 0,
        # audit (c) care bonus, per species
        "care_total_production_days": defaultdict(int),
        "care_bonus_lost_days": defaultdict(int),
        # audit (d) idle land
        "idle_by_day": {},  # day -> {weeds, empty}
        "dig_count": 0,
        "new_plant_after_d21": defaultdict(int),
        # yield/plant
        "harvest_units": defaultdict(int),   # crop -> cumulative yield-decrease units
        "plant_count": defaultdict(int),     # crop -> distinct plant instances observed
        "action_name_tokens": Counter(),
        "market_name_tokens": Counter(),
        "n_steps_seen": 0,
    }


TRACKED_CROPS = ("WHEAT", "STRAWBERRY", "MELON", "TOMATO", "CARROT")


def process_seat(steps, seat, st):
    prev_quadrants = None
    # tracking dict for tile continuity across day-end snapshots (care-bonus only)
    animal_track = {}  # (r,c) -> {'species':..,'placed_day':..,'counter':..,'last_yield':..}
    prev_farm = None   # farm state at t-1, used to resolve HARVEST tile positions precisely

    n = len(steps)
    for t in range(n):
        day, hour = t // 24, t % 24
        obs = steps[t][seat]["observation"]
        act = steps[t][seat]["action"]
        farm = obs["farms"][seat]
        st["n_steps_seen"] += 1

        # ---- precise harvest-event detection (HARVEST fully empties a PLANT
        # tile back to None; steps[t]['action'] is the action that transformed
        # obs[t-1] -> obs[t], verified empirically -- see module docstring).
        # Reading the pre-harvest tile from prev_farm (t-1) gives the exact
        # units collected by THIS harvest, matching tools_win/berry_gold.py's
        # precedent method (HARVEST action + unit position) rather than a
        # once-a-day yield delta, which undercounts fast-cycling crops like
        # WHEAT (a tile can be planted, matured and harvested inside one day).
        if prev_farm is not None:
            for (ux, uy), sa in aligned_units_and_subactions(prev_farm, act):
                if not sa or sa[0] != "HARVEST":
                    continue
                if 0 <= uy < len(prev_farm["tiles"]) and 0 <= ux < len(prev_farm["tiles"][uy]):
                    tile_before = prev_farm["tiles"][uy][ux]
                    if isinstance(tile_before, dict) and tile_before.get("kind") == "PLANT":
                        crop = tile_before.get("crop")
                        if crop in TRACKED_CROPS:
                            st["harvest_units"][crop] += tile_before.get("yield_units", 0) or 0

        # ---- action-stream tallies (every step) ----
        acts = all_actions(act)
        mkts = market_actions(act)
        for a in acts:
            tok = a[0]
            st["action_name_tokens"][tok] += 1
            if tok == "DROP":
                st["drop_count"] += 1
            elif tok == "PICKUP":
                st["pickup_count"] += 1
            elif tok in MOVE_TOKENS:
                st["move_count"] += 1
            elif tok == "FERTILIZE":
                st["fertilize_count"] += 1
            elif tok == "COLLECT_FERTILIZER":
                st["collect_fertilizer_count"] += 1
            elif tok == "DIG":
                st["dig_count"] += 1
            elif tok == "PLANT" and len(a) > 1:
                if a[1] in TRACKED_CROPS:
                    st["plant_count"][a[1]] += 1
                if day > 21:
                    st["new_plant_after_d21"][a[1]] += 1

        prices = obs.get("market", {}).get("prices", {})
        for m in mkts:
            tok = m[0]
            st["market_name_tokens"][tok] += 1
            if tok == "SELL":
                _, prod, qty = m[0], m[1], (m[2] if len(m) > 2 else 0)
                price = prices.get(prod, 0)
                st["sales"][prod]["units"] += qty
                st["sales"][prod]["revenue"] += qty * price
                st["sell_hour_units"][hour][prod] += qty
                st["sell_hour_orders"][hour] += 1
            elif tok == "BUY_PRODUCT":
                _, prod, qty = m[0], m[1], (m[2] if len(m) > 2 else 0)
                st["buys_product"][prod] += qty
            elif tok == "BUY_SEED":
                _, prod, qty = m[0], m[1], (m[2] if len(m) > 2 else 0)
                st["buys_seed"][prod] += qty
            elif tok == "HIRE":
                st["hires_by_day"][day] += 1
                if st["first_day"]["hire"] is None:
                    st["first_day"]["hire"] = day
            elif tok == "BUY_ANIMAL":
                sp = m[1] if len(m) > 1 else None
                qty = m[2] if len(m) > 2 else 1
                st["buys_animal"][sp] += qty
                if sp == "COW" and st["first_day"]["buy_cow"] is None:
                    st["first_day"]["buy_cow"] = day
                elif sp == "SHEEP" and st["first_day"]["buy_sheep"] is None:
                    st["first_day"]["buy_sheep"] = day
                elif sp == "GOOSE" and st["first_day"]["buy_goose"] is None:
                    st["first_day"]["buy_goose"] = day

        # ---- land quadrant first-purchase detection (any step) ----
        curq = set(farm.get("unlocked_quadrants") or [])
        if prev_quadrants is None:
            prev_quadrants = curq
        else:
            newly = curq - prev_quadrants
            for q in newly:
                key = "buy_land_%s" % q
                if key in st["first_day"] and st["first_day"][key] is None:
                    st["first_day"][key] = day
            prev_quadrants = curq

        # ---- schedule checkpoints (hour==12, selected days) ----
        if hour == CHECKPOINT_HOUR and day in CHECKPOINT_DAYS:
            st["schedule"][day] = snapshot_farm(farm)

        # ---- day-end (hour==23) tile audits ----
        if hour == MOVE_HOUR:
            weeds = 0
            empty = 0
            for r, row in enumerate(farm["tiles"]):
                for c, cell in enumerate(row):
                    if cell is None:
                        empty += 1
                        continue
                    if cell == "LOCKED":
                        continue
                    kind = cell.get("kind")
                    if kind == "WEED":
                        weeds += 1
                        continue
                    if kind == "PLANT":
                        crop = cell.get("crop")
                        pd = cell.get("planted_day")
                        # strawberry fertilizer/water night-coverage
                        if crop == "STRAWBERRY":
                            age = day - pd if pd is not None else None
                            if age in STRAWBERRY_NIGHT_AGES:
                                st["strawberry_night_checks"] += 1
                                watered_ok = bool(cell.get("watered_today"))
                                fert_ok = (cell.get("fertilized_until_day", -1) or -1) >= day
                                if watered_ok:
                                    st["strawberry_watered_ok"] += 1
                                if fert_ok:
                                    st["strawberry_fert_ok"] += 1
                                if watered_ok and fert_ok:
                                    st["strawberry_both_ok"] += 1
                    elif kind in ("PASTURE", "COOP"):
                        species = cell.get("animal")
                        if species not in ANIMALS:
                            continue
                        pdday = cell.get("placed_day")
                        yld = cell.get("yield_units", 0) or 0
                        fed = bool(cell.get("fed_today"))
                        cared = bool(cell.get("cared_today"))
                        key = (r, c)
                        prev = animal_track.get(key)
                        if prev is None or prev["species"] != species or prev["placed_day"] != pdday:
                            animal_track[key] = {
                                "species": species, "placed_day": pdday,
                                "counter": 0, "last_yield": yld,
                            }
                        else:
                            delta = yld - prev["last_yield"]
                            if delta > 0:
                                st["care_total_production_days"][species] += 1
                                if not fed and prev["counter"] > 0:
                                    st["care_bonus_lost_days"][species] += 1
                            if fed and cared:
                                prev["counter"] += 1
                            prev["last_yield"] = yld
            if day in IDLE_DAY_RANGE:
                st["idle_by_day"][day] = {"weeds": weeds, "empty": empty}

        prev_farm = farm

    return st


def finalize_seat(st, meta):
    total_sold_units = sum(v["units"] for v in st["sales"].values())
    hour23_units = sum(st["sell_hour_units"].get(23, {}).values())
    share_hour23 = (hour23_units / total_sold_units) if total_sold_units else None

    straw_plants = st["plant_count"].get("STRAWBERRY", 0)
    wheat_plants = st["plant_count"].get("WHEAT", 0)
    straw_units_per_plant = (st["harvest_units"].get("STRAWBERRY", 0) / straw_plants) if straw_plants else None
    wheat_units_per_plant = (st["harvest_units"].get("WHEAT", 0) / wheat_plants) if wheat_plants else None

    care = {}
    for sp in ANIMALS:
        tot = st["care_total_production_days"].get(sp, 0)
        lost = st["care_bonus_lost_days"].get(sp, 0)
        care[sp] = {
            "total_production_days": tot,
            "bonus_lost_days": lost,
            "bonus_lost_pct": (100.0 * lost / tot) if tot else None,
        }

    straw_cov = {
        "night_checks": st["strawberry_night_checks"],
        "watered_pct": (100.0 * st["strawberry_watered_ok"] / st["strawberry_night_checks"]) if st["strawberry_night_checks"] else None,
        "fert_pct": (100.0 * st["strawberry_fert_ok"] / st["strawberry_night_checks"]) if st["strawberry_night_checks"] else None,
        "both_pct": (100.0 * st["strawberry_both_ok"] / st["strawberry_night_checks"]) if st["strawberry_night_checks"] else None,
    }

    return {
        "meta": meta,
        "schedule": {str(d): st["schedule"].get(d) for d in CHECKPOINT_DAYS},
        "sales": {k: v for k, v in st["sales"].items()},
        "buys_product": dict(st["buys_product"]),
        "buys_seed": dict(st["buys_seed"]),
        "buys_animal": dict(st["buys_animal"]),
        "fertilizer_bought": st["buys_product"].get("FERTILIZER", 0),
        "fertilizer_sold_units": st["sales"].get("FERTILIZER", {}).get("units", 0),
        "hires_total": sum(st["hires_by_day"].values()),
        "hires_by_day": dict(st["hires_by_day"]),
        "first_day": st["first_day"],
        "audit_a_sell_cadence": {
            "sell_hour_units": {str(h): dict(v) for h, v in st["sell_hour_units"].items()},
            "sell_hour_orders": dict(st["sell_hour_orders"]),
            "total_sold_units": total_sold_units,
            "hour23_units": hour23_units,
            "share_hour23_pct": (share_hour23 * 100.0) if share_hour23 is not None else None,
            "drop_count": st["drop_count"],
            "pickup_count": st["pickup_count"],
            "move_count": st["move_count"],
        },
        "audit_b_fertilizer": {
            "fertilize_count": st["fertilize_count"],
            "collect_fertilizer_count": st["collect_fertilizer_count"],
            "fertilizer_bought": st["buys_product"].get("FERTILIZER", 0),
            "fertilizer_sold": st["sales"].get("FERTILIZER", {}).get("units", 0),
            "strawberry_coverage": straw_cov,
        },
        "audit_c_care_bonus": care,
        "audit_d_idle_land": {
            "by_day": {str(d): v for d, v in st["idle_by_day"].items()},
            "dig_count": st["dig_count"],
            "new_plant_after_d21": dict(st["new_plant_after_d21"]),
        },
        "yield_per_plant": {
            "strawberry_harvest_units": st["harvest_units"].get("STRAWBERRY", 0),
            "strawberry_plants": straw_plants,
            "strawberry_units_per_plant": straw_units_per_plant,
            "wheat_harvest_units": st["harvest_units"].get("WHEAT", 0),
            "wheat_plants": wheat_plants,
            "wheat_units_per_plant": wheat_units_per_plant,
        },
        "action_name_tokens": dict(st["action_name_tokens"]),
        "market_name_tokens": dict(st["market_name_tokens"]),
        "n_steps_seen": st["n_steps_seen"],
    }


def load_census(path):
    data = json.load(open(path, encoding="utf-8"))
    by_key = {}
    for e in data:
        by_key[(e["ep"], e["seat"])] = e
    return by_key


def h100_of_first100(steps, seat):
    """Recompute the family key locally (cross-check against census), sha1 of
    the JSON of that seat's first 100 actions (steps 1..100), first 16 hex."""
    acts = [steps[t][seat]["action"] for t in range(1, 101) if t < len(steps)]
    blob = json.dumps(acts, sort_keys=True).encode("utf-8")
    return hashlib.sha1(blob).hexdigest()[:16]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mindate", help="YYYY-MM-DD, only files with mtime >= this local date are used")
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--census", default=None)
    ap.add_argument("--out-report", default=None)
    ap.add_argument("--out-json", default=None)
    ap.add_argument("--verify-h100", action="store_true", help="recompute h100 locally and cross-check vs census")
    args = ap.parse_args()

    default_data_dir, default_census = default_paths()
    data_dir = args.data_dir or default_data_dir
    census_path = args.census or default_census
    out_report = args.out_report or (
        r"D:\kaggle\kaggriculture\intel_notes\top_schedule_0904.md"
        if os.path.isdir(r"D:\kaggle\kaggriculture\intel_notes")
        else "/mnt/d/kaggle/kaggriculture/intel_notes/top_schedule_0904.md"
    )
    out_json = args.out_json or (
        r"D:\kaggle\data\census\top_schedule_0904.json"
        if os.path.isdir(r"D:\kaggle\data\census")
        else "/mnt/d/kaggle/data/census/top_schedule_0904.json"
    )

    mindate_ts = parse_mindate(args.mindate)
    files = find_fresh_files(data_dir, mindate_ts)
    census = load_census(census_path)

    print("fresh files found: %d" % len(files), file=sys.stderr)

    seat_results = []
    parse_failures = []
    h100_mismatches = []

    for fp in files:
        ep = os.path.splitext(os.path.basename(fp))[0]
        try:
            rep = json.load(open(fp, encoding="utf-8"))
            if not isinstance(rep, dict):
                raise ValueError("top-level JSON is %s, not a replay dict" % type(rep).__name__)
        except Exception as e:
            parse_failures.append((ep, "load: %r" % e))
            continue
        steps = rep.get("steps")
        if not steps:
            parse_failures.append((ep, "no steps"))
            continue
        rewards = rep.get("rewards")
        for seat in (0, 1):
            ckey = (ep, seat)
            cmeta = census.get(ckey)
            if cmeta is None:
                parse_failures.append((ep, "seat %d missing from census" % seat))
                continue
            try:
                if args.verify_h100:
                    local_h100 = h100_of_first100(steps, seat)
                    if local_h100 != cmeta.get("h100"):
                        h100_mismatches.append((ep, seat, local_h100, cmeta.get("h100")))
                st = new_seat_state()
                process_seat(steps, seat, st)
                meta = {
                    "ep": ep, "seat": seat, "team": cmeta.get("team"),
                    "rating": cmeta.get("rating"), "bank_census": cmeta.get("bank"),
                    "h100": cmeta.get("h100"), "won": cmeta.get("won"),
                    "shops": cmeta.get("shops"),
                    "final_money_rewards": rewards[seat] if rewards and len(rewards) > seat else None,
                }
                seat_results.append(finalize_seat(st, meta))
            except Exception as e:
                parse_failures.append((ep, "seat %d process: %r" % (seat, e)))

    print("seats processed: %d/40" % len(seat_results), file=sys.stderr)
    if parse_failures:
        print("parse failures: %r" % parse_failures, file=sys.stderr)
    if h100_mismatches:
        print("h100 mismatches: %r" % h100_mismatches, file=sys.stderr)

    # ---- clustering ----
    clusters = defaultdict(list)
    for r in seat_results:
        clusters[r["meta"]["h100"]].append(r)
    cluster_sizes = sorted(((k, len(v)) for k, v in clusters.items()), key=lambda x: -x[1])

    DOMINANT = "9f55bedac5a10d6f"
    excl_dominant = [r for r in seat_results if r["meta"]["h100"] != DOMINANT]

    payload = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "mindate": args.mindate,
        "data_dir": data_dir,
        "census_path": census_path,
        "n_files": len(files),
        "n_seats": len(seat_results),
        "parse_failures": parse_failures,
        "cluster_sizes": cluster_sizes,
        "seats": seat_results,
    }

    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    print("wrote %s (%d bytes)" % (out_json, os.path.getsize(out_json)), file=sys.stderr)

    write_report(out_report, files, seat_results, parse_failures, clusters, cluster_sizes, excl_dominant, DOMINANT, args.mindate, data_dir, census_path)
    print("wrote %s" % out_report, file=sys.stderr)


# ---------------------------------------------------------------------------
# Report rendering
# ---------------------------------------------------------------------------

def mean(xs):
    xs = [x for x in xs if x is not None]
    return statistics.fmean(xs) if xs else None


def fmt(x, nd=1):
    if x is None:
        return "-"
    if isinstance(x, float):
        return ("%." + str(nd) + "f") % x
    return str(x)


def agg_schedule(seats):
    """Average schedule metrics across seats, per checkpoint day."""
    out = {}
    for d in CHECKPOINT_DAYS:
        pts = [s["schedule"].get(str(d)) for s in seats]
        pts = [p for p in pts if p]
        if not pts:
            out[d] = None
            continue
        row = {
            "money": mean([p["money"] for p in pts]),
            "cows": mean([p["cows"] for p in pts]),
            "sheep": mean([p["sheep"] for p in pts]),
            "geese": mean([p["geese"] for p in pts]),
            "hands": mean([p["hands"] for p in pts]),
            "weeds": mean([p["weeds"] for p in pts]),
            "empty": mean([p["empty"] for p in pts]),
        }
        for c in CROPS:
            row["tile_" + c] = mean([p["tiles"][c] for p in pts])
        out[d] = row
    return out


def agg_sales(seats):
    prods = set()
    for s in seats:
        prods.update(s["sales"].keys())
    out = {}
    for p in sorted(prods):
        out[p] = {
            "units": mean([s["sales"].get(p, {}).get("units", 0) for s in seats]),
            "revenue": mean([s["sales"].get(p, {}).get("revenue", 0.0) for s in seats]),
        }
    return out


def agg_first_day(seats):
    keys = ["buy_cow", "buy_sheep", "buy_goose", "hire", "buy_land_NE", "buy_land_SW", "buy_land_SE"]
    out = {}
    for k in keys:
        vals = [s["first_day"].get(k) for s in seats]
        vals_present = [v for v in vals if v is not None]
        out[k] = {
            "mean": mean(vals_present),
            "n_ever": len(vals_present),
            "n_total": len(seats),
        }
    return out


def agg_audits(seats):
    a = {
        "share_hour23_pct": mean([s["audit_a_sell_cadence"]["share_hour23_pct"] for s in seats]),
        "drop_count": mean([s["audit_a_sell_cadence"]["drop_count"] for s in seats]),
        "pickup_count": mean([s["audit_a_sell_cadence"]["pickup_count"] for s in seats]),
        "move_count": mean([s["audit_a_sell_cadence"]["move_count"] for s in seats]),
    }
    b = {
        "fertilize_count": mean([s["audit_b_fertilizer"]["fertilize_count"] for s in seats]),
        "collect_fertilizer_count": mean([s["audit_b_fertilizer"]["collect_fertilizer_count"] for s in seats]),
        "fertilizer_bought": mean([s["audit_b_fertilizer"]["fertilizer_bought"] for s in seats]),
        "fertilizer_sold": mean([s["audit_b_fertilizer"]["fertilizer_sold"] for s in seats]),
        "straw_watered_pct": mean([s["audit_b_fertilizer"]["strawberry_coverage"]["watered_pct"] for s in seats]),
        "straw_fert_pct": mean([s["audit_b_fertilizer"]["strawberry_coverage"]["fert_pct"] for s in seats]),
        "straw_both_pct": mean([s["audit_b_fertilizer"]["strawberry_coverage"]["both_pct"] for s in seats]),
    }
    c = {}
    for sp in ANIMALS:
        c[sp] = {
            "total_production_days": mean([s["audit_c_care_bonus"][sp]["total_production_days"] for s in seats]),
            "bonus_lost_pct": mean([s["audit_c_care_bonus"][sp]["bonus_lost_pct"] for s in seats]),
        }
    d = {
        "dig_count": mean([s["audit_d_idle_land"]["dig_count"] for s in seats]),
        "weeds_d15": mean([s["audit_d_idle_land"]["by_day"].get("15", {}).get("weeds") for s in seats]),
        "weeds_d24": mean([s["audit_d_idle_land"]["by_day"].get("24", {}).get("weeds") for s in seats]),
        "weeds_d29": mean([s["audit_d_idle_land"]["by_day"].get("29", {}).get("weeds") for s in seats]),
        "empty_d24": mean([s["audit_d_idle_land"]["by_day"].get("24", {}).get("empty") for s in seats]),
    }
    return a, b, c, d


def agg_yield(seats):
    return {
        "straw_units_per_plant": mean([s["yield_per_plant"]["strawberry_units_per_plant"] for s in seats]),
        "wheat_units_per_plant": mean([s["yield_per_plant"]["wheat_units_per_plant"] for s in seats]),
    }


def write_report(path, files, seat_results, parse_failures, clusters, cluster_sizes, excl_dominant, dominant_key, mindate, data_dir, census_path):
    lines = []
    P = lines.append
    P("# 顶层(rating>=2300)Kaggriculture 时间表 + 四项机制审计 — 0904")
    P("")
    P("来源: `%s`(MINDATE=%s 筛出的新鲜回放,mtime 今日)+ 家族表 `%s`。" % (data_dir, mindate, census_path))
    P("")
    P("**覆盖率**: 文件 %d/20 读取成功 · 席位 %d/40 处理成功" % (len(files), len(seat_results))
      + ("(解析失败 %d 条,见文末)" % len(parse_failures) if parse_failures else "(零解析失败)") + "。")
    P("")
    P("**口径约定**(经实测校准,写死在脚本注释里):`steps[t]['observation']` 是"
      "`steps[t]['action']` **执行之后**的状态(用一次干净的 BUY_LAND 解锁 + 一次 SELL 后钱数变化两条独立证据核实,"
      "都在同一个 index 落地,不是 t+1);day=t//24, hour=t%24 与 obs 自带的 day/hour 字段完全一致,直接用 index 取。"
      "动物计数按 `tile['animal']` 取,不管 tile kind 是 PASTURE 还是 COOP。"
      "BUY_LAND 动作本身不带方向参数,新解锁的象限用 `unlocked_quadrants` 集合的日间新增元素回填。"
      "所有\"日终\"审计((b)莓覆盖/(c)照料奖励/(d)杂草空地)统一取 hour=23 快照;"
      "schedule 表按题目要求取 hour=12。")
    P("")
    P("**族群/簇**(h100 = 该席前 100 步动作 JSON 的 sha1 前 16 位,来自家族表,未在本脚本内重算):")
    P("")
    P("| h100 | 席位数 |")
    P("|---|---|")
    for k, n in cluster_sizes:
        tag = "  <- 主导簇(同一队 16712863,爬取方式导致,不计入下方主聚合)" if k == dominant_key else ""
        P("| `%s` | %d%s |" % (k, n, tag))
    P("")
    P("下面所有\"总体\"聚合表都写的是 **excluding %s**(即排除主导簇的 20 席);"
      "该簇单独在其自己的小节里报一遍,以免被算作 20 个独立样本稀释/主导均值。" % dominant_key)
    P("")

    def render_group(name, seats):
        P("## %s(n=%d 席)" % (name, len(seats)))
        P("")
        sched = agg_schedule(seats)
        P("### 时间表(hour=12 快照,均值)")
        P("")
        header = ["day", "money", "cows", "sheep", "geese", "hands"] + ["t_" + c[:4] for c in CROPS] + ["weeds", "empty"]
        P("| " + " | ".join(header) + " |")
        P("|" + "---|" * len(header))
        for d in CHECKPOINT_DAYS:
            row = sched.get(d)
            if not row:
                continue
            vals = [str(d), fmt(row["money"], 0), fmt(row["cows"]), fmt(row["sheep"]), fmt(row["geese"]), fmt(row["hands"])]
            vals += [fmt(row["tile_" + c]) for c in CROPS]
            vals += [fmt(row["weeds"]), fmt(row["empty"])]
            P("| " + " | ".join(vals) + " |")
        P("")

        sales = agg_sales(seats)
        P("### 累计卖出(均值,单位数 / 收入)")
        P("")
        P("| product | units | revenue |")
        P("|---|---|---|")
        for p, v in sales.items():
            P("| %s | %s | %s |" % (p, fmt(v["units"]), fmt(v["revenue"], 0)))
        P("")

        buyp = defaultdict(list)
        buys_ = defaultdict(list)
        for s in seats:
            for k, v in s["buys_product"].items():
                buyp[k].append(v)
            for k, v in s["buys_seed"].items():
                buys_[k].append(v)
        P("### 累计买入(均值)")
        P("")
        P("| product | BUY_PRODUCT units | BUY_SEED units |")
        P("|---|---|---|")
        allp = sorted(set(list(buyp.keys()) + list(buys_.keys())))
        for p in allp:
            P("| %s | %s | %s |" % (p, fmt(mean(buyp.get(p, []))), fmt(mean(buys_.get(p, [])))))
        P("")

        fd = agg_first_day(seats)
        P("### 首次发生日(均值,仅在发生过的席位里取平均;n_ever = 发生过/总席位)")
        P("")
        P("| 事件 | 首日均值 | n_ever/n_total |")
        P("|---|---|---|")
        for k, v in fd.items():
            P("| %s | %s | %d/%d |" % (k, fmt(v["mean"]), v["n_ever"], v["n_total"]))
        P("")

        a, b, c, d_ = agg_audits(seats)
        P("### 审计(a) 卖单节奏")
        P("")
        P("- hour23 出货占比(均值): **%s%%**" % fmt(a["share_hour23_pct"]))
        P("- DROP/局: %s · PICKUP/局: %s · 移动(NORTH/SOUTH/EAST/WEST)/局: %s" %
          (fmt(a["drop_count"]), fmt(a["pickup_count"]), fmt(a["move_count"])))
        P("")
        P("### 审计(b) 肥料经济")
        P("")
        P("- FERTILIZE/局: %s · COLLECT_FERTILIZER/局: %s · 肥料买入(单位): %s · 肥料卖出(单位): %s" %
          (fmt(b["fertilize_count"]), fmt(b["collect_fertilizer_count"]), fmt(b["fertilizer_bought"]), fmt(b["fertilizer_sold"])))
        P("- 草莓\"产出夜\"(age∈{9,11,13,15},hour23)覆盖率: 浇水 **%s%%** · 施肥窗 **%s%%** · 两者皆达 **%s%%**" %
          (fmt(b["straw_watered_pct"]), fmt(b["straw_fert_pct"]), fmt(b["straw_both_pct"])))
        P("")
        P("### 审计(c) 照料奖励丢失(按物种)")
        P("")
        P("| species | 产出日/局(均值) | 奖励丢失占比 |")
        P("|---|---|---|")
        for sp in ANIMALS:
            P("| %s | %s | %s%% |" % (sp, fmt(c[sp]["total_production_days"]), fmt(c[sp]["bonus_lost_pct"])))
        P("")
        P("### 审计(d) 闲置地")
        P("")
        P("- DIG/局(均值): %s" % fmt(d_["dig_count"]))
        P("- 杂草块数: d15 **%s** -> d24 **%s** -> d29 **%s**;空地块数 d24 **%s**" %
          (fmt(d_["weeds_d15"]), fmt(d_["weeds_d24"]), fmt(d_["weeds_d29"]), fmt(d_["empty_d24"])))
        P("")

        y = agg_yield(seats)
        P("### 单株产量")
        P("")
        P("- 草莓 units/株(均值): **%s**" % fmt(y["straw_units_per_plant"]))
        P("- 小麦 units/株(均值): **%s**" % fmt(y["wheat_units_per_plant"]))
        P("")

    # main aggregate: excluding dominant
    render_group("总体聚合(排除主导簇 %s)" % dominant_key, excl_dominant)

    # dominant cluster alone
    render_group("主导簇 %s(同一队 16712863,单独一段,不计入上面)" % dominant_key, clusters.get(dominant_key, []))

    # per-cluster (n>=2, excluding dominant), each its own small section
    P("## 各簇分别聚合(n>=2,不含主导簇)")
    P("")
    for k, n in cluster_sizes:
        if k == dominant_key or n < 2:
            continue
        render_group("簇 `%s`" % k, clusters[k])

    # singleton clusters listed, not separately aggregated (n=1 -> "aggregate" == the seat itself)
    singles = [k for k, n in cluster_sizes if n == 1 and k != dominant_key]
    if singles:
        P("## 单席簇(n=1,共 %d 个,已并入\"总体聚合(排除主导簇)\",不再单独开表)" % len(singles))
        P("")
        P("`" + "`, `".join(singles) + "`")
        P("")

    # per-seat table (compact)
    P("## 逐席速览(全部 %d 席)" % len(seat_results))
    P("")
    P("| ep | seat | team | rating | h100 | won | d29money | d29 cow/sheep/goose | straw u/plant | wheat u/plant | hour23出货% | 照料丢失%(cow) |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in sorted(seat_results, key=lambda r: (r["meta"]["h100"], r["meta"]["ep"], r["meta"]["seat"])):
        m = s["meta"]
        d29 = s["schedule"].get("29") or {}
        P("| %s | %d | %s | %s | %s | %s | %s | %d/%d/%d | %s | %s | %s | %s |" % (
            m["ep"], m["seat"], m["team"], fmt(m["rating"], 0), m["h100"][:8], m["won"],
            fmt(d29.get("money"), 0),
            d29.get("cows", 0), d29.get("sheep", 0), d29.get("geese", 0),
            fmt(s["yield_per_plant"]["strawberry_units_per_plant"]),
            fmt(s["yield_per_plant"]["wheat_units_per_plant"]),
            fmt(s["audit_a_sell_cadence"]["share_hour23_pct"]),
            fmt(s["audit_c_care_bonus"]["COW"]["bonus_lost_pct"]),
        ))
    P("")

    # comparison vs our own agent
    P("## 对比: 顶层聚合(排除 9f55)vs 我方 vN12u")
    P("")
    a, b, c, d_ = agg_audits(excl_dominant)
    sched29 = agg_schedule(excl_dominant).get(29) or {}
    y = agg_yield(excl_dominant)
    sales = agg_sales(excl_dominant)

    def g_units(prod):
        return sales.get(prod, {}).get("units")

    rows = [
        ("cows @d29", fmt(sched29.get("cows")), "5.8"),
        ("sheep @d29", fmt(sched29.get("sheep")), "5.6"),
        ("geese @d29", fmt(sched29.get("geese")), "3.1"),
        ("hands @d29", fmt(sched29.get("hands")), "9-11"),
        ("milk sold (units)", fmt(g_units("MILK")), "~134"),
        ("wool sold (units)", fmt(g_units("WOOL")), "~131"),
        ("strawberry sold (units)", fmt(g_units("STRAWBERRY")), "~193"),
        ("wheat sold (units)", fmt(g_units("WHEAT")), "~190"),
        ("eggs sold (units)", fmt(g_units("EGG")), "~108"),
        ("fertilizer sold (units)", fmt(b["fertilizer_sold"]), "~258"),
        ("fertilizer bought (units)", fmt(b["fertilizer_bought"]), "~10"),
        ("DROP/game", fmt(a["drop_count"]), "~168"),
        ("PICKUP/game", fmt(a["pickup_count"]), "~223"),
        ("moves/game", fmt(a["move_count"]), "~4077"),
        ("strawberry units/plant", fmt(y["straw_units_per_plant"]), "~5.6"),
        ("weeds after d24", fmt(d_["weeds_d24"]), "14-27"),
    ]
    P("| 指标 | 顶层聚合(排除9f55) | vN12u(自家可比局) |")
    P("|---|---|---|")
    for name, top, mine in rows:
        P("| %s | %s | %s |" % (name, top, mine))
    P("")
    P("(vN12u 数字为题目给出的参照值,未在本次回放里重算;WATER/FEED/CARE 计次未在本审计里对齐同一按局计数口径,未列入对比表。)")
    P("")

    if parse_failures:
        P("## 解析失败明细")
        P("")
        for ep, msg in parse_failures:
            P("- %s: %s" % (ep, msg))
        P("")

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    main()
