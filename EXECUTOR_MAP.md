# EXECUTOR_MAP — dispatch layer of `dev/vN22a.py`

Target: `/home/mio/kaggriculture/dev/vN22a.py`, 1108 lines, md5 `a7356c543a72b9022ef2365c84a598a3`.
All line numbers below refer to that file. Facts only; knob values are the ones literally shipped in `_P` (line 36) and `_V` (line 26).

---

## 1. Per-step control flow of `agent(obs)` (299-1108)

| lines | what runs |
|---|---|
| 299-317 | unpack `obs`: farm, `private.shed/seeds/inventories`, market inv+prices. `_PX['hist']` reset at d0h0 (312); price history appended per day (`hist`) and per hour (`hh`, kept to last 48) |
| 320-333 | `_scan(obs)` (def 69-150) — pure per-tile classification over unlocked quadrants; counts n_cow/n_sheep/n_goose |
| 336 | `judge(obs, scan)` (def 156-179) — CTX: day/hour/phase, `shop_counts`, opponent portrait, market |
| 342-372 | market pre-pass: `sells`/`buys` lists, `_sup_of` (344-358), `sell_all` (362-366), `own`/`n_owned` (367-370), `wheat_have` (371), `unfed_now` (372) |
| 375-376 | `plan(ctx, state, _P, _V)` (def 186-297) → PLAN (caps, cut dates, `fert_keep`, `feed_keep`, `sell_now`, land target, `day29`) |
| 384-434 | **SELL**. d29 h>=20 total liquidation (384-385); else 6 products every hour (424-429), FERTILIZER above `fert_keep` (430), WHEAT above `feed_keep+2` on an hour phase (431-432). Sorted by descending *quantity* (433), h0 cap (434, inert) |
| 436-443 | `n_plots_m` (436); d0h0 hard-coded opening buys (438-443) |
| 444-522 | **BUY queue `Q`**, order = priority: today's feed (448-449) → hires (451-457) → land (460) → herd (462-479) → strawberry ramp (480-496) → tomato (498-500) → melon waves (501-510) → wheat fill (511-516) → fertilizer (517-519) → tomorrow's feed (520-522). `room` computed at 486-489 |
| 523-533 | optional category reorder `bo_mode` (inert, =0) |
| 534-548 | **cash greedy**: hires first, first 3 exempt from `reserve` (536-539); then `Q` items, partial fills allowed, land all-or-nothing (541-548) |
| 549-554 | assemble `market`, truncated `[:10]`; normal order = `sells + feed_o + hire_o + rest_o` (554) |
| 556-611 | dispatch preamble: `units` (560), `_LAST.clear()` at d0h0 (562), `_DEM` (564-567), `_SUP` (568-586), reference prices `px()` (587-602), `shed_left` (604), structure reserve `R` (605-607), `near_free`/`crop_free` (608-609), `labor_fac` (611) |
| 613-680 | **task generation** from tiles: `T()` helper (619-621), `late` multiplier (622), double loop (623-680) |
| 681-694 | logistics: BUILD tasks (686-689), `pools` (690-692), `free_slots` (693-694) |
| 696-721 | `dist`/`shed_near`/`carried_value` (696-703); zone assignment `_home`/`_zf` (705-721, inert at `zone_k=1.0`) |
| 722-813 | `unit_options(ui, inv_)` — per-unit option list |
| 815-818 | `claimed`, `ops`, `inv_of` (parallel to `units`), `free_units` |
| 819-1008 | seven optional pre-passes; **all off** except `end_drop_mode==2` (918-923) which only fires on day>=29 |
| 1009-1058 | **greedy auction** (main dispatcher) |
| 1059-1077 | remaining units → `['PASS']`; `prepos` reposition inert (1062) |
| 1078-1106 | debug prints only (`DISPATCH_DEBUG`) |
| 1108 | `return {'farmer': ops[0], 'hands': ops[1:], 'market': market}` |

Note: expected sell revenue `est[0]` is added to `cash` at 435 *before* purchases are sized, i.e. the queue spends money the sells have not yet realized (justified by the engine note at 341).

---

## 2. Data structures

**Tiles** — `me['tiles'][y][x]`, 10x10. `None` = free (105-106); otherwise a dict with `kind` ∈ `PLANT`/`WEED`/`PASTURE`/`COOP`.
PLANT fields read: `crop`, `planted_day`, `yield_units`, `watered_today`, `fertilized_until_day`, `consecutive_unwatered`.
PASTURE/COOP fields read: `animal`, `fed_today`, `cared_today`, `fertilizer_available`, `yield_units`, `consecutive_unfed`.
Quadrant origins `(0,0)/(5,0)/(0,5)/(5,5)` gated by `unlocked_quadrants` (97-99). `SHED = {(4,4),(5,4),(4,5),(5,5)}` (line 9).

**Units** — `units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]` (560). A unit *is* an `(x,y)` tuple: no id, no role, no persistent state. Index 0 = farmer.
**Inventories** — `inv_of[ui] = dict(invs[ui]) if ui < len(invs) else {}` (817), positionally parallel to `units`. Never mutated during dispatch (only `pools` and `claimed` are).
**Shed / seeds** — `priv['shed']`, `priv['seeds']`, item→count dicts.

**`tasks`** — list of dicts built only by `T()` (619-621):
`{'kind', 'tile', 'act', 'val', 'need', 'pool'}`; `'taken'` is added lazily on assignment and always read via `.get('taken')`.
- `kind` ∈ WATER, HARVEST, FERTILIZE, FEED, CARE, COLLECT_FERTILIZER, DIG, BUILD
- `tile` = `(x,y)`, or `None` for BUILD (slot picked at scoring time)
- `act` = the literal emitted action, e.g. `['WATER']`, `['BUILD_PASTURE']`
- `val` = float $, already multiplied by `_TK[kind]` (618; all `tk_*` = 1.0)
- `need` ∈ `None` / `'WHEAT'` / `'FERT'` — a **hard filter**: a unit not carrying the item never sees the task (744-745)
- `pool` ∈ `None` / `'build_p'` / `'build_c'`

PLANT, PICKUP, DROP, PLACE are **not** tasks — they are synthesized per-unit inside `unit_options` (762-812).

**`_score`** (727-738):
```
_sc = (val + stick_bonus) * stick_mult * (adj_k if d==1) * _zf(ui,tile) / (1 + cwk*d)
```
- `stick_bonus = _V['stick'] = 25.796` iff `_LAST[ui][1] == tile` (728-729) — same tile, any kind
- `stick_mult = 1.0`, `adj_k = 1.0`, `_zf ≡ 1.0` (`zone_k=1.0` ⇒ `_home` stays empty, 711)
- `cwk = _V['walk']/20 = 1.172356` (726). Discount `1/(1+cwk*d)`: d0 1.000, d1 0.460, d2 0.299, d3 0.221, d4 0.176, d5 0.146, d8 0.096, d10 0.079, d15 0.054
- the 8-feature multiplier at 731-737 is dead (`_W = ()`, line 27); `cw` at 726 is assigned and never read

**Greedy assignment** (1009-1058): `for _round in range(n_units)` — each round rescans *every* free unit's *entire* option list and takes the single global argmax (1010-1014, strict `>` so the first-encountered wins ties; `free_units` is a set of small ints so ties favour the lower index = farmer). One unit assigned per round, then `free_units.discard(ui)` (1058). Break when no positive option exists anywhere (1015).
Conflict handling: `x['taken']=True` on the task (1020), `claimed.add(tile)` for the tile (1020/1032/1056), and `pools[...]` decrements for seeds/wheat/fert/animals (1043, 1051, 1056). `claimed` gates build slots (756), place targets (766), plant targets (809).
`_UO` (722, 739-751) caches the scored option list per `(ui, sorted(inv))`; `taken` is filtered *after* the cache (753-754), so scores never change within the hour.

**`_LAST`** — module-global dict (line 29), cleared only at d0h0 (562), so it persists across hours for the whole episode. Written on task assignment (1023) and by the inert pre-passes (900, 917, 923, 931, 949, 960, 976, 990, 1008) — **never** after `place`/`pickup`/`drop`/`plant` (1031-1057).

---

## 3. Movement and action model

- `_mv` (58-63) returns exactly one of `EAST`/`WEST`/`SOUTH`/`NORTH`, x-axis resolved first, or `None` when already on the tile. **No diagonals, no pathfinding, no obstacle test** — pure coordinate comparison, so the path is always an L (all horizontal, then all vertical). `dist` is Manhattan (696).
- **One action per unit per hour.** Every assignment writes a single-element list, except `['PICKUP', item, k]` (1044, 1052) and `['PLACE', sp]` (1033).
- `ops[ui] = [m] if m else x['act']` (1022) ⇒ a unit **steps this hour and acts only on the hour it is already standing on the tile**. A task at distance d consumes d move-hours + 1 act-hour.
- **No commitment across hours**: `tasks`/`taken`/`claimed` are rebuilt from scratch each call, so a unit mid-walk can be re-targeted next hour by a better option. The only persistence, `_ROUTE` (981-992, 1024-1030), needs `route_mode` = 0.
- `reach_gate` (749, 759): any option with `d > 23 - hour` is **dropped entirely** (not deprioritised).

**DROP** (option 793-805, exec 1053-1054): walk to `shed_near(u)` then `['DROP']`. Value `cv * liq / (1+cwk*ds)`.
- `carried_value` (698-703): sums MILK/WOOL/EGG/STRAWBERRY/MELON/TOMATO at reference price. WHEAT counted only when `unfed_total == 0` (701); FERTILIZER only when `due_total == 0` (702); COW/SHEEP/GOOSE never counted.
- `liq` (804) `= max(drop_k * (6.0 if d29&h>=15 else 1.0), min(1, n_car/drop_full_n) if _risk else 0, 1.0 if last_chance&reachable else 0)`.
- With shipped knobs `drop_risk_frac=0.0`, `drop_risk_h=0`, the left disjunct of `_risk` (803) is `_load >= 0.0 and hour >= 0` = **always true**, so `_risk == _reachable`. With `drop_eve_mode=1`, `drop_eve_margin=0`: `_reachable = (hour+ds+1 <= 23)`, `_last_chance = (hour+ds+1 >= 23)` (799-800).
- ⇒ on a normal day `liq = max(0.1469, min(1, n_car/10))`, and `liq = 1.0` only in the single hour where `hour+ds+1 == 23`.

**PICKUP WHEAT** (783-785): requires `day>0`, `pools['WHEAT']>0`, `unfed_total - _carried_wheat > 0`, and the unit carrying **zero** wheat. `k = min(6, deficit, pool)`; value `_V['feed'] * k * 0.9 / (1+cwk*ds)`. `_carried_wheat` (779) sums wheat across **all** units (`feed_net_carried=1`); the distance-aware variant (776-777) needs mode 2.
**PICKUP FERTILIZER** (786-789): `due_total - _carried_fert > 0`, unit carrying zero fert. `k = min(7, deficit, pool)`; value `max(0, fert_k*p_straw*2 - p_fert) * k * 0.7 / (1+cwk*ds)`.
**PICKUP animal** (770-773): pool>0, an unclaimed empty pen exists, unit carries no animal. Value `_V['fetch']=139.31`. Species chosen only on arrival (1039-1041).
**PLACE** (764-769, 1031-1033): unit already carrying COW/SHEEP → nearest unclaimed empty PASTURE; GOOSE → COOP. Value `_V['place']=308.09`.
**PLANT** (806-812, 1055-1057): `hour <= 20`, `pools['PLANT_'+crop] > 0`; target = nearest unclaimed tile in `crop_free`. Value `base * labor_fac / (1+cwk*d)`; base = straw 365.98, melon 450.0, wheat 104.73, tomato 300.0 (`plant_tomato_v`). `_pq` quota (806) = 999 (inert).
**BUILD** (686-689, 746-747, 755-760): generated with `tile=None`; the slot is `free_slots[pool][0]`, i.e. the free tile nearest (4,4). Count = `max(0, wait_p - len(pastures_empty))`, where `wait_p`/`wait_c` (684-685) count animals in the shed plus animals in every inventory.
**SELL is never a unit action** — produce reaches the market only through the shed (via DROP, or the engine's night auto-deposit noted at line 5).
**Farmer vs hands**: no difference in the dispatcher. The farmer is `units[0]` and its op goes to the `'farmer'` key (1108). The only index-sensitive paths are `berry_keeper_unit` (933) and `zone_mode`'s tail-index selection (967) — both off. Feed/seed/animal pools are shared.

---

## 4. Task generators

**WATER** (635-644). Gate: `not watered_today`, and not (MELON at/past harvest age or `yu>=6`), and not (WHEAT `age>=5`). `late = late_k = 2.0` when hour>=18 (622); `_due_b = 1.0` (`due_boost_k=0`).
- `dying = (age<=0) or (cu>=1)` (636) ⇒ `wv = (_V['water'] + 0.3*pv) * water_dying_k(6.0)` — dominates everything else
- STRAWBERRY (638): full `p_straw` **only** on a production night (`age>=9` and `(age-9)%2==0`) **and** `fu >= day` (already fertilized today); otherwise 0. Plus idle floor `_V['water']*water_idle_k` = 3.96. `water_anticipate` (which would credit a pending fertilize) = 0
- WHEAT (639): `(2.0 if fu>=day else 1.0) * p_wheat * wheat_water_k(2.0)` for `2<=age<=4`; `p_wheat*wheat_w0_k(0.0)` for age<=1; else 0. Plus idle floor
- MELON (640): `(2.0 if fu>=day else 1.0) * p_melon` for `6<=age<=12 and yu<6`; else 0. Plus idle floor
- TOMATO (641): `p_tomato` for `7<=age<=10 and fu>=day`; else idle floor

**HARVEST — crops** (645-655), all `max(1,yu)` or `yu` × reference price × a coefficient:
- STRAWBERRY (645-649): `yu * p_straw * (harv_full_k 0.9 if yu>=4 else harv_part_k 0.5)`. `straw_cap_harvest`/`straw_expire_k` branches dead (both 0)
- TOMATO (650-651): `yu * p_tomato * (0.95 if yu>=3 or age>=11 else 0.6)`
- MELON (652-653): fires at `age >= melon_harvest_age (10)` (the `melon_water_first=0` disjunct makes `age==10` unconditional). `max(1,yu) * p_melon * 0.9`
- WHEAT (654-655): `age>=5` or `yu>=wheat_yu_cut(3)` or (`age>=4` and watered). `max(1,yu) * p_wheat * 0.8`

**FERTILIZE** (656-666), `need='FERT'`, `elif`-chained so at most one per tile:
- STRAWBERRY (657-660): `fu<day` and window from `straw_fert_mode=1` ⇒ `age ∈ 9..10 ∪ 13..14`. Value `(fert_k * p_straw * 2.0 * straw_fert_val_k) - p_fert` = `1.416*p_straw - p_fert`
- WHEAT (661-662): `1<=age<=3`, `fu<day`, `3*p_wheat - p_fert > 0`, `day >= wheat_fert_from(10)`. Value `(3*p_wheat - p_fert) * wheat_fert_k`. At p_wheat≈25 / p_fert≈100 the gate is negative ⇒ effectively never fires
- TOMATO (663-664): `7<=age<=10`, `fu<day`. Value `fert_k*p_tomato*2 - p_fert`
- MELON (665-666): `5<=age<=9`, `fu<day`, `yu<6`, `day>=fert_melon_from(0)`, `yu+(10-age) < 6`. Value `fert_k*p_melon*0.6 - p_fert`

**FEED** (671-673), `need='WHEAT'`: `day>0` and `not fed_today`. Value `(_V['feed'] 171.91 + feed_bonus_k*p_prod (0) + 450.0 if consecutive_unfed>=1) * late * feed_eve_k(1.0)`.
**CARE** (674-675): `not cared_today`. Value `max(care_k*p_prod[sp], care_min 0) * late` ≈ `p_prod`.
**COLLECT_FERTILIZER** (676-677): `fertilizer_available`. Value `max(p_fert, collect_min 28.77) * (1 + collect_perish_k 1.0)` = 2× fert price.
**HARVEST — animals** (678-680): `yu>0`. Value `yu * p_prod[sp] * (0.9 if yu >= _MAXH[sp]-1 else 0.5*0.8 = 0.4)`; `_MAXH` cow/sheep 6, goose 4 (603).
**DIG** (667-668): every WEED tile, flat `_V['dig'] = 8.24`. No `late`, no price scaling.
**BUILD** (686-689): `_V['build'] = 330.22` each; `build_days` gate inert.

**PLANT / `room` coupling.** Purchases: `room = max(0, |frees \ SHED| - _R_m - sum(seeds.values()))` (486-489), where `_R_m` reserves pen tiles for the herd target `reserve_days=1` ahead (487-488); every `BUY_SEED` decrements `room` (494, 500, 504, 507, 510, 516). Dispatch recomputes the same reservation as `R` (605-607) and withholds the R shed-nearest free tiles: `crop_free = near_free[R:]` (608-609). Cut dates come from PLAN and gate the pools to 0 (691-692).

**Reference prices** used in every formula above: `px(it, d)` (591-599) with `ref_px_mode=2` ⇒ `max(current price, mean of last 24 hourly prices)`. `px_forecast` = 0, so the supply/demand forecast at 587-590 is dead.

---

## 5. Inefficiencies visible in the code (facts)

1. **No lookahead in the auction.** 1009-1058: each round takes the global argmax and assigns one unit; task values never decay as other tasks are taken, and no unit's post-assignment position enters any later score.
2. **Walking is never batched.** 1022 emits one step; `taken`/`claimed` are hour-local (815, 1020). A unit 6 tiles away spends 6 hours walking and is re-auctioned every hour. `route_mode` (981-992, 1024-1030) is the only batching mechanism and is 0.
3. **The distance discount overwhelms value.** `cwk = 1.1724` (726, 730): a $450 melon planting 5 tiles away scores $65.6, losing to an adjacent $171.9 FEED at $79.1. Far work is structurally uncompetitive regardless of value.
4. **`reach_gate` deletes rather than defers.** 749/759: after ~h16 every option beyond 7 tiles vanishes from the option list.
5. **Planting is one-tile-per-unit-per-hour.** 806-812 offers only the single nearest free tile per crop, and `labor_fac` (611) multiplies every plant value by 0.35 as soon as `n_plots >= plant_labor_k(6.0) * (n_units-1)`. Seeds bought in the market block therefore sit in `seeds` while tiles stay empty (measured: 78% of empty-tile hours had seeds on hand).
6. **R shed-nearest tiles are withheld from crops** (608-609) based on a *future* herd shortfall (605-607), even when no animal is waiting.
7. **Replant is never chained to harvest.** HARVEST emits only `['HARVEST']` (649/651/653/655); the tile re-enters `frees` only on the next hour's `_scan` (105-106), and then must win the auction as a plant option. Every rotation costs ≥1 idle tile-hour.
8. **DROP is valued at a fraction of cargo.** Per §3, on a normal day `liq = max(0.1469, n_car/10)`. Three melons at $250 with the shed 3 steps away score `750 * 0.3 / 4.52 = $50` — under a single adjacent FEED. Produce rides in inventories for hours; `liq` reaches 1.0 only in the exact hour where `hour+ds+1 == 23` (799-800).
9. **Leftover input goods are stranded.** WHEAT/FERTILIZER are excluded from `carried_value` while any animal is unfed or any tile is due (701-702), so a unit holding 4 surplus wheat has no DROP incentive — and cannot top up either, because `pickup` requires `inv_.get('WHEAT',0) == 0` (783, 786).
10. **The stick bonus is blind to logistics.** `_LAST[ui]` is written only on task assignment (1023), never after place/pickup/drop/plant (1031-1057), so a unit that just walked to the shed carries no continuity credit; and the $25.80 is added *before* the distance discount (730), so it is worth $11.9 at d=1.
11. **Strawberry water/fertilize are mutually blocking within the hour.** WATER pays `p_straw` only if `fu >= day` (638) — i.e. only after FERTILIZE already executed — while FERTILIZE needs a unit already carrying fert (745). Both are auctioned in the same hour with no ordering, and `water_anticipate` (638) = 0.
12. **Weeds are effectively never dug.** `_V['dig'] = 8.24` flat (668) vs the $3.96 water floor; at d=2 a DIG scores $2.46. WEED tiles are not in `frees` (105-106, 134-135), so every un-dug weed permanently removes a tile from `room` (489) and `crop_free` (608).
13. **Two tile budgets disagree.** `free_slots` for BUILD sorts all of `frees` with no `c not in SHED` filter (693-694), while `room` (489) and `near_free` (608) both apply it.
14. **Market list truncation is quantity-ordered.** `sells.sort(key=lambda o: -o[2])` (433) sorts by *count*, not value; `market = (sells + feed_o + hire_o + rest_o)[:10]` (554) puts sells ahead of hires and purchases, so tail orders (land, animals, seeds) are silently dropped on busy hours.
15. **`unfed_total - _carried_wheat` is farm-global.** 779, 783: one unit holding 6 wheat anywhere on the map suppresses the wheat-pickup option for every other unit; the proximity-aware variant (776-777) needs `feed_net_carried == 2`.
16. **Idle units do nothing.** 1059-1061: units with no positive option get `['PASS']`; `prepos` repositioning (1062-1077) is 0.
17. **Wheat readiness diverges between scan and dispatch for day<8.** `_scan` uses `wh_cut = wheat_cut_early(3)` (129-131) while the dispatcher uses `age>=5 / age>=4+watered` (654). Currently inert (the scan list feeds only `wheat_seed_ahead` and `prepos`, both 0).
18. **Large dead surface.** `_W` multiplier (27, 731-737), `_zf` zoning (711-721, `zone_k=1.0` ⇒ `_home` empty), `_PT` override (28, 283-288), and seven pre-passes (819-1008: `routine_mode`, `fert_chain`, `chain_first`, `berry_keeper`, `zone_mode`, `route_mode`, `chain_lock` all 0). Only `end_drop_mode==2` (918-923) is live, and only on day>=29.

---

## 6. Glossary — `_P` knobs read by the dispatch section (556-1108)

**Live (non-default effect under shipped values):**
- `late_k` 2.0 — multiplies WATER/FEED/CARE/animal-HARVEST value from hour 18 (622)
- `water_dying_k` 6.0 — multiplier for age<=0 or `cu>=1` tiles (637)
- `water_idle_k` 0.1 — floor added to every non-urgent WATER, = $3.96 (638-641)
- `wheat_water_k` 2.0 — wheat watering multiplier in the age 2-4 window (639)
- `melon_harvest_age` 10 — melon harvest threshold, also suppresses melon watering (635, 652)
- `wheat_yu_cut` 3 — yield_units threshold that forces a wheat harvest (654)
- `harv_full_k` 0.9 / `harv_part_k` 0.5 — full vs partial harvest coefficients (649, 680)
- `straw_fert_mode` 1 — strawberry fertilize window = age 9-10 ∪ 13-14 (656-657)
- `straw_fert_val_k` 1.0 — scales the strawberry fertilize payoff (660)
- `wheat_fert_k` 1.0 / `wheat_fert_from` 10 — wheat fertilize scale and start day (661-662)
- `fert_melon_from` 0 — melon fertilize start day (665)
- `collect_perish_k` 1.0 — doubles COLLECT_FERTILIZER value (677)
- `plant_labor_k` 6.0 — plots-per-hand threshold above which plant value × 0.35 (611)
- `plant_tomato_v` 300.0 — base plant value for tomato (807)
- `reserve_days` 1 — days of herd growth reserved as pen tiles ⇒ `R` (606)
- `herd_scale` 0.9966 — scales the herd schedule used for `R` (606-607)
- `drop_k` (in `_V`) / `drop_full_n` 10 — DROP liquidity floor and the count at which liq hits 1.0 (804)
- `drop_eve_mode` 1 / `drop_eve_margin` 0 — per-unit last-departure DROP test `hour+ds+1` vs 23 (799-800)
- `drop_risk_frac` 0.0 / `drop_risk_h` 0 — make the `_risk` left disjunct always true ⇒ `_risk == _reachable` (803)
- `end_drop_mode` 2 / `end_drop_dl` 21 — day-29 forced return-to-shed pre-pass (798, 801-802, 918-923)
- `reach_gate` 1 — drop options with `d > 23-hour` (749, 759)
- `feed_net_carried` 1 — count carried wheat farm-wide when sizing the feed deficit (779)
- `feed_eve_k` 1.0 / `feed_eve_h` 16 — evening FEED multiplier (673)
- `care_min` 0.0 — floor on CARE value (675)
- `ref_px_mode` 2 — reference price = `max(now, 24h mean)` (596-599)
- `tk_water/harv/fert/feed/care/coll/dig/build` all 1.0 — per-kind value multipliers applied in `T()` (618, 620)
- `adj_k` 1.0 / `stick_mult` 1.0 / `zone_k` 1.0 — the three multiplicative terms of `_score`, all neutral (730)

**Inert under shipped values (branch never taken):**
- `routine_mode` 0 — static group/round-robin scheduler (819-909)
- `fert_chain` 0 — fertilize-in-place pre-pass (910-917)
- `chain_first` 0 — do-any-task-on-current-tile pre-pass (924-931)
- `berry_keeper` 0, `berry_keeper_unit` 0, `berry_keeper_h` 20 — dedicated strawberry unit (932-960)
- `zone_mode` 0, `zone_keep` 2, `zone_size` 20, `zone_fert_h` 18 — serpentine zone assignment (961-980)
- `route_mode` 0, `route_r` 2, `route_n` 3, `route_minval` 30.0 — multi-hour route queue (981-992, 1024-1030)
- `chain_lock` 0, `chain_min` 0.0 — lock a unit to its previous tile (993-1008)
- `prepos` 0, `prepos_h` 21 — idle-unit repositioning (1062-1077)
- `due_boost_k` 0.0 — hour-of-day ramp on WATER/FERTILIZE (615, 643)
- `feed_boost_k` 0.0 — hour-of-day ramp on FEED (617, 673)
- `feed_bonus_k` 0.0 — adds a share of product price to FEED (673)
- `plant_quota_k` 0.0 / `plant_quota_b` 0.0 ⇒ `_pq = 999`, no per-hour planting cap (806, 808)
- `build_days` 0 — would gate BUILD to every Nth day (687, 689)
- `drop_prod_only` 0 — would exclude WHEAT/FERTILIZER from DROP accounting entirely (701-702, 905)
- `water_anticipate` 0 — would credit strawberry water for a *pending* fertilize (638)
- `melon_water_first` 0 — would require watered-today before the age-10 melon harvest (635, 652)
- `wheat_harvest_mode` 0 — would drop the watered-today condition at age 4 (654)
- `wheat_w0_k` 0.0 — wheat watering value at age<=1 (639)
- `straw_cap_harvest` 0 / `straw_expire_k` 0.0 — yield-cap and over-age forced strawberry harvest (648-649)
- `px_forecast` 0 / `px_horizon` 1.0 — supply/demand price forecast instead of `px()` (587-592)
