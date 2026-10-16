import os, sys, json, collections
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/tools"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/intent")
import kagsim, grand_arena as GA
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
opp = json.load(open("/mnt/d/kaggle/data/analysis/elite_reps/105967027_s1.json")); sp = int(opp["seat"]); me = 1 - sp
a = GA.load_agent("/mnt/d/kaggle/kaggriculture/dev_vX1.py", "dbg"); M = a
import lp_replan as LR
g = kagsim.Game(1000003)
DAY = int(sys.argv[1]) if len(sys.argv) > 1 else 9
for i in range(DAY * 24 + 1):
    o = g.observe(me)
    if o["day"] == DAY and o["hour"] == 0:
        P = M.PLAN
        state, stock, money, nq = LR.build_state(o, DAY, dict(P[DAY].get("fert") or {}))
        print("existing animals:", collections.Counter(A for A, d in state["animals"]), "plants:", collections.Counter(LR.LSP.CROP_OF.get(L, L) for L, d in state["plants"]), "money", money, "nq", nq)
        for d in range(DAY - 1, DAY + 4):
            r = P[d]; print("plan d%d herd" % d, {A: r[A] for A in ("GOOSE", "COW", "SHEEP")}, "occ", {c: r[c] for c in ("WHEAT", "STRAWBERRY", "MELON", "CARROT")}, "m", r.get("m"), "n", r.get("n"))
        fix, days = LR.commitments(P, DAY, 30, state)
        sm = collections.Counter(); sn = collections.Counter()
        for (A, d), v in fix["m"].items(): sm[A] += v
        for (L, d), v in fix["n"].items(): sn[LR.LSP.CROP_OF[L]] += v
        print("fixed future placements:", dict(sm), "fixed future plantings:", dict(sn), "days", min(days), max(days))
        break
    A = M.agent(o)
    b = opp["tape"][i] if i < len(opp["tape"]) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
