# -*- coding: utf-8 -*-
# vX 作物逐日追踪:同局(对手带+种子)跑候选, 每天 h0 打印 各作物 格数/龄分布/产量和/连续未浇>=2 数, 以及当天 HARVEST/WATER/PLANT/FERTILIZE 次数。
# 用法: VX_PLAN=.. python intent/vx_trace_crops.py <agent.py> <opp tape json> [seed] [crop,crop]
import os, sys, json, collections
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
ag = sys.argv[1]; opp = json.load(open(sys.argv[2])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else int(opp["seed"])
crops = (sys.argv[4] if len(sys.argv) > 4 else "MELON,STRAWBERRY,WHEAT").split(",")
a = GA.load_agent(ag, "trc"); sp = int(opp.get("seat", 0)); me = 1 - sp
g = kagsim.Game(seed)
acts = collections.Counter(); sells = collections.Counter()
def snap(o, day):
    t = o["farms"][me]["tiles"]; out = []
    for c in crops:
        n = 0; ages = collections.Counter(); ysum = 0; dry2 = 0
        for y, row in enumerate(t):
            for x, cell in enumerate(row):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT" and cell.get("crop") == c:
                    n += 1; ages[day - int(cell.get("planted_day", day))] += 1; ysum += int(cell.get("yield_units", 0) or 0)
                    if int(cell.get("consecutive_unwatered", 0) or 0) >= 2: dry2 += 1
        out.append("%s n%2d y%3d dry2 %d ages %s" % (c[:3], n, ysum, dry2, " ".join("%d:%d" % kv for kv in sorted(ages.items()))))
    return out
for i in range(720):
    o = g.observe(me); day, hour = o["day"], o["hour"]
    if hour == 0:
        if day > 0:
            print("d%02d 动作 H%d W%d P%d F%d 卖 %s" % (day - 1, acts["HARVEST"], acts["WATER"], acts["PLANT"], acts["FERTILIZE"], " ".join("%s%d" % (k[:2], v) for k, v in sorted(sells.items()))))
        acts.clear(); sells.clear()
        sh = (o.get("private") or {}).get("shed") or {}
        print("d%02d h0 钱 %6.0f 仓 %s" % (day, o["farms"][me]["money"], " ".join("%s%d" % (k[:2], v) for k, v in sorted(sh.items()) if v)))
        for line in snap(o, day): print("      " + line)
    if i == 719: break
    try: A = a.agent(o)
    except Exception as e: A = dict(PASS); print("EXC", e)
    for u in [A.get("farmer")] + list(A.get("hands") or []):
        if u: acts[u[0]] += 1
    for m in A.get("market") or []:
        if m and m[0] == "SELL": sells[m[1]] += int(m[2])
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
f = g.observe(0)["farms"]; print("终局 我 %.0f 对手 %.0f" % (f[me]["money"], f[sp]["money"]))
