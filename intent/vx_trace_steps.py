# -*- coding: utf-8 -*-
# 逐步追踪:某局某几天, 每步打印各单位 位置+动作, 与指定作物格集合的变化。用法: VX_PLAN=.. python intent/vx_trace_steps.py <agent.py> <opp tape> <seed> <day0> <day1> [crop]
import os, sys, json
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
ag, opp, seed, d0, d1 = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
crop = sys.argv[6] if len(sys.argv) > 6 else "MELON"
a = GA.load_agent(ag, "trs"); sp = int(opp.get("seat", 0)); me = 1 - sp
g = kagsim.Game(seed)
def tiles_of(o):
    t = o["farms"][me]["tiles"]; return sorted((x, y) for y, row in enumerate(t) for x, c in enumerate(row) if isinstance(c, dict) and c.get("kind") == "PLANT" and c.get("crop") == crop)
def kinds(o):
    t = o["farms"][me]["tiles"]; return {(x, y): (c.get("kind") if isinstance(c, dict) else c) for y, row in enumerate(t) for x, c in enumerate(row)}
prev = None
for i in range(720):
    o = g.observe(me); day, hour = o["day"], o["hour"]
    if i == 719: break
    try: A = a.agent(o)
    except Exception as e: A = dict(PASS); print("EXC", e)
    if d0 <= day <= d1:
        cur = tiles_of(o)
        if cur != prev:
            print("  d%d h%d %s 格: %s" % (day, hour, crop, cur))
        prev = cur
        f = o["farms"][me]
        units = [("F", f["farmer"], A.get("farmer"))] + [("H%d" % k, h, (A.get("hands") or [None] * 9)[k] if k < len(A.get("hands") or []) else None) for k, h in enumerate(f.get("hands") or [])]
        print("d%d h%02d $%.0f | %s | mkt %s" % (day, hour, f["money"], "  ".join("%s@%s %s" % (n, tuple(p), act) for n, p, act in units), A.get("market")))
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
