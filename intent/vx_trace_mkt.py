# -*- coding: utf-8 -*-
# 市场逐步追踪:某局某几天, 每步打印 现金变化 + 市场单 + 市场价(卖出品)。用法: VX_PLAN=.. python intent/vx_trace_mkt.py <agent.py> <opp tape> <seed> <day0> <day1>
import os, sys, json
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
ag, opp, seed, d0, d1 = sys.argv[1], json.load(open(sys.argv[2])), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
a = GA.load_agent(ag, "trm"); sp = int(opp.get("seat", 0)); me = 1 - sp
g = kagsim.Game(seed); last = None
for i in range(720):
    o = g.observe(me); day, hour = o["day"], o["hour"]; f = o["farms"][me]; cash = f["money"]
    if i == 719: break
    try: A = a.agent(o)
    except Exception as e: A = dict(PASS); print("EXC", e)
    if d0 <= day <= d1:
        px = (o.get("market") or {}).get("prices") or {}
        inv = (o.get("market") or {}).get("inventory") or {}
        if hour == 0:
            sh = (o.get("private") or {}).get("shed") or {}
            print("== d%d h0 $%.0f 仓 %s | 店 %s" % (day, cash, " ".join("%s%d" % (k[:2], v) for k, v in sorted(sh.items()) if v), (o.get("town") or {}).get("unlocked_shops")))
            print("   价 %s" % " ".join("%s:%.0f/%s" % (k[:3], px.get(k, 0), inv.get(k, "?")) for k in ("FERTILIZER", "WOOL", "MILK", "STRAWBERRY", "WHEAT", "MELON", "CARROT", "TOMATO", "EGG")))
        if A.get("market") or (last is not None and abs(cash - last) > 0.5):
            print("   h%02d $%.0f (%+.0f) %s" % (hour, cash, cash - (last if last is not None else cash), A.get("market")))
    last = cash
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
