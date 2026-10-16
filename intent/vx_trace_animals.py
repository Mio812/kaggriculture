# -*- coding: utf-8 -*-
# 畜群逐日账:每天 h23(日终前)每头畜的 fed_today / cared_today / pending_care_bonus / yield_units, 与当天畜群 HARVEST 数;
#   算「喂+照料齐全」的畜·日占比, 以及奶/毛/蛋的理论产量 vs 实际卖量。用法: VX_PLAN=.. python intent/vx_trace_animals.py <agent.py> <opp tape> [seed]
import os, sys, json, collections
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
ag = sys.argv[1]; opp = json.load(open(sys.argv[2])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else int(opp["seed"])
a = GA.load_agent(ag, "tra"); sp = int(opp.get("seat", 0)); me = 1 - sp
g = kagsim.Game(seed)
tot = collections.Counter(); sells = collections.Counter()
for i in range(720):
    o = g.observe(me); day, hour = o["day"], o["hour"]
    if hour == 23:
        c = collections.Counter()
        for row in o["farms"][me]["tiles"]:
            for t in row:
                if isinstance(t, dict) and t.get("animal"):
                    c["n"] += 1; c["fed"] += int(bool(t.get("fed_today"))); c["cared"] += int(bool(t.get("cared_today")))
                    c["both"] += int(bool(t.get("fed_today")) and bool(t.get("cared_today"))); c["held"] += int(t.get("yield_units") or 0)
                    c["unfed2"] += int((t.get("consecutive_unfed") or 0) >= 1)
        tot.update(c)
        if day in (3, 6, 9, 12, 15, 18, 21, 24, 27):
            print("d%02d 畜 %2d 喂 %2d 照料 %2d 齐全 %2d 手里待收 %2d 未喂过 %d" % (day, c["n"], c["fed"], c["cared"], c["both"], c["held"], c["unfed2"]))
    if i == 719: break
    try: A = a.agent(o)
    except Exception as e: A = dict(PASS)
    for m in A.get("market") or []:
        if m and m[0] == "SELL" and m[1] in ("MILK", "WOOL", "EGG"): sells[m[1]] += int(m[2])
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
print("季合计 畜·日 %d 喂 %d(%.0f%%) 照料 %d(%.0f%%) 齐全 %d(%.0f%%) | 卖 奶 %d 毛 %d 蛋 %d" % (tot["n"], tot["fed"], 100.0 * tot["fed"] / max(1, tot["n"]), tot["cared"], 100.0 * tot["cared"] / max(1, tot["n"]), tot["both"], 100.0 * tot["both"] / max(1, tot["n"]), sells["MILK"], sells["WOOL"], sells["EGG"]))
