# -*- coding: utf-8 -*-
# 畜产逐日账:每天 h0 各畜种 头数 / 待收产量之和(= 当天能收到的), 季合计产量 vs 卖量。用法同 vx_trace_animals.py
import os, sys, json, collections
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
ag = sys.argv[1]; opp = json.load(open(sys.argv[2])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else int(opp["seed"])
a = GA.load_agent(ag, "try"); sp = int(opp.get("seat", 0)); me = 1 - sp
g = kagsim.Game(seed)
prod = collections.Counter(); cowdays = collections.Counter(); placed = {}
for i in range(720):
    o = g.observe(me); day, hour = o["day"], o["hour"]
    if hour == 0:
        c = collections.Counter(); y = collections.Counter()
        for yy, row in enumerate(o["farms"][me]["tiles"]):
            for xx, t in enumerate(row):
                if isinstance(t, dict) and t.get("animal"):
                    k = t["animal"]; c[k] += 1; y[k] += int(t.get("yield_units") or 0)
                    placed.setdefault((xx, yy, k), int(t.get("placed_day", day)))
        for k in ("COW", "SHEEP", "GOOSE"):
            prod[k] += y[k]; cowdays[k] += c[k]
        if day % 3 == 0:
            print("d%02d 牛 %d 待收奶 %2d | 羊 %d 待收毛 %2d | 鹅 %d 待收蛋 %2d" % (day, c["COW"], y["COW"], c["SHEEP"], y["SHEEP"], c["GOOSE"], y["GOOSE"]))
    if i == 719: break
    try: A = a.agent(o)
    except Exception as e: A = dict(PASS)
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
pd = collections.Counter()
for (x, yy, k), d in placed.items(): pd[k] += d
print("季合计 h0 待收(≈产量):奶 %d(牛·日 %d, 均放置日 %.1f) 毛 %d(羊·日 %d, %.1f) 蛋 %d(鹅·日 %d, %.1f)" % (prod["COW"], cowdays["COW"], pd["COW"] / max(1, sum(1 for k in placed if k[2] == "COW")), prod["SHEEP"], cowdays["SHEEP"], pd["SHEEP"] / max(1, sum(1 for k in placed if k[2] == "SHEEP")), prod["GOOSE"], cowdays["GOOSE"], pd["GOOSE"] / max(1, sum(1 for k in placed if k[2] == "GOOSE"))))
