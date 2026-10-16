# -*- coding: utf-8 -*-
# 0914 开局矩阵(顶端人群型):对手 = 我方路线 d0-d1 骨架 + 普查里 ≥2600 段常见 step0 麦单(合成), 看 pump/buy5/shiji 三种开局的 d0h23 钱与 d1 雇工
import sys, json, copy, collections
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); import kagsim
R0 = json.load(open("/mnt/d/kaggle/data/index/routes_tetsutani.json"))["routes"]["0"]; N = 48
def clip(T): return [{"farmer": list(a.get("farmer") or ["PASS"]), "hands": [list(h) for h in (a.get("hands") or [])], "market": [list(m) for m in (a.get("market") or [])]} for a in T[:N]]
base = clip(R0); hire_anim = [m for m in base[1]["market"] if m[0] in ("HIRE", "BUY_ANIMAL")]
B = lambda n: ["BUY_PRODUCT", "WHEAT", n]; S = lambda n: ["SELL", "WHEAT", n]
TOP = {"B13": [B(13)], "无麦单": [], "B5": [B(5)], "B30": [B(30)], "B95 S90": [B(95), S(90)], "B37": [B(37)], "B13 S13 B13": [B(13), S(13), B(13)], "B43 S38": [B(43), S(38)],
       "B20": [B(20)], "B6": [B(6)], "B30 S1000": [B(30), S(1000)], "B13 B10 S30(Shiji)": [B(13), B(10), S(30)], "B13 B30 S30(泵)": [B(13), B(30), S(30)]}
opps = []
for nm, m0 in TOP.items():
    T = copy.deepcopy(base); T[0]["market"] = [list(m) for m in m0]; T[1]["market"] = ([B(5)] if not any(m[0] == "BUY_PRODUCT" for m in m0) else []) + hire_anim
    opps.append((nm, T))
C = collections.OrderedDict()
C["pump"] = (base[0]["market"], base[1]["market"]); C["buy5"] = ([B(5)], hire_anim); C["shiji"] = ([B(13), B(10), S(30)], base[1]["market"])
def run(mine, opp, my_seat):
    g = kagsim.Game(1000003); rec = {}
    for t in range(N):
        a, b = (mine[t], opp[t]) if my_seat == 0 else (opp[t], mine[t]); g.step(a, b)
        if t in (23, 24):
            for s, tag in ((my_seat, "me"), (1 - my_seat, "op")):
                o = g.observe(s); rec[(tag, t)] = (o["farms"][s]["money"], len(o["private"]["inventories"]), g.telemetry(s)["refused_hire"])
    return rec
print("%-8s | %-20s | 我 d0h23(席0/席1) 拒雇 | 对手 d0h23 拒雇" % ("候选", "对手开局"))
for cname, (m0, m1) in C.items():
    mine = copy.deepcopy(base); mine[0]["market"] = [list(m) for m in m0]; mine[1]["market"] = [list(m) for m in m1]
    for nm, opp in opps:
        r0 = run(mine, opp, 0); r1 = run(mine, opp, 1)
        print("%-8s | %-20s | %5.0f / %5.0f  拒 %d/%d | %5.0f / %5.0f 拒 %d/%d" % (cname, nm, r0[("me", 23)][0], r1[("me", 23)][0], r0[("me", 24)][2], r1[("me", 24)][2], r0[("op", 23)][0], r1[("op", 23)][0], r0[("op", 24)][2], r1[("op", 24)][2]))
