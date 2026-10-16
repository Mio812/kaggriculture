# -*- coding: utf-8 -*-
# 0914 现金闸 v2 效果直测(48 步):dev_vT7(vT7i 旗标)× OPEN∈{pump,shiji} × guard=1 对寄生/重泵开局录带 → d0h23 钱, d1 单位数, 闸删单日志
import os, sys, json
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); import kagsim
ENV = {"ROUTES_FILE": "/mnt/d/kaggle/data/index/routes_tetsutani_v3.json", "VT7_SELL_LEAD": "1", "VT7_SELL_FIRST": "1", "VT7_LEAD_N": "8", "VT7_LEAD_XDRAIN": "1", "VT7_DEAD_STOCK": "1",
       "VT7_TOMBLOCK": "1", "VT7_TB_MIN_PF": "2", "VT7_TB_MIN_MONEY": "12000", "VT7_TB_MIN_DEF": "0", "VT7_TOM_MIN_PF": "3", "VT7_TOM_MIN_MONEY": "12000"}
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
tapes = []
for nm in ("108793594_s0", "108716203_s1", "108704786_s0", "108734171_s0", "108644459_s0"):
    P = json.load(open("/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s.json" % nm)); tapes.append((P["name"][:12], P["tape"], int(P["seed"]), int(P["seat"])))
V3 = json.load(open("/mnt/d/kaggle/data/index/routes_tetsutani_v3.json"))["routes"]
for k in ("40", "55", "46", "29", "19"): tapes.append(("v3:" + k, V3[k], 1000003, 0))
def load(open_mode, guard):
    for k, v in ENV.items(): os.environ[k] = v
    os.environ["VT7_OPEN"] = open_mode; os.environ["VT7_CASH_GUARD"] = guard
    sys.path.insert(0, "/mnt/d/kaggle/kaggriculture")
    if "dev_vT7" in sys.modules: del sys.modules["dev_vT7"]
    import dev_vT7; return dev_vT7
for open_mode in ("pump", "shiji", "buy5"):
    for guard in ("0", "1"):
        M = load(open_mode, guard)
        for nm, T, seed, opp_seat in tapes:
            my = 1 - opp_seat
            g = kagsim.Game(seed); m23 = None; u = None
            for t in range(48):
                o = g.observe(my); a = M.agent(o); b = T[t] if t < len(T) else PASS
                g.step(a, b) if my == 0 else g.step(b, a)
                if t == 23: m23 = g.observe(my)["farms"][my]["money"]
                if t == 24: u = len(g.observe(my)["private"]["inventories"])
            m47 = g.observe(my)["farms"][my]["money"]
            print("OPEN=%-5s guard=%s | %-12s | d0h23 %4.0f d1单位 u%d d1h23 %4.0f | 删单 %s" % (open_mode, guard, nm, m23, u, m47, M._state.get("cg_log", [])))
