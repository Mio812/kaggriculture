# -*- coding: utf-8 -*-
# 0914 开局壳/现金闸直测:dev_vT7(vT7i 旗标)× {pump, buy5, shiji} × {guard 0/1} 对 Shiji 录带(原局种子)与标准泵录带(Jacky Chan)
import os, sys, json, importlib
sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); import kagsim
ENV = {"ROUTES_FILE": "/mnt/d/kaggle/data/index/routes_tetsutani_v3.json", "VT7_SELL_LEAD": "1", "VT7_SELL_FIRST": "1", "VT7_LEAD_N": "8", "VT7_LEAD_XDRAIN": "1", "VT7_DEAD_STOCK": "1",
       "VT7_TOMBLOCK": "1", "VT7_TB_MIN_PF": "2", "VT7_TB_MIN_MONEY": "12000", "VT7_TB_MIN_DEF": "0", "VT7_TOM_MIN_PF": "3", "VT7_TOM_MIN_MONEY": "12000"}
tapes = {}
for nm in ("108793594_s0", "108734171_s0", "108716203_s1", "108704786_s0"):
    P = json.load(open("/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s.json" % nm)); tapes[nm] = P
def load(open_mode, guard):
    for k, v in ENV.items(): os.environ[k] = v
    os.environ["VT7_OPEN"] = open_mode; os.environ["VT7_CASH_GUARD"] = guard
    sys.path.insert(0, "/mnt/d/kaggle/kaggriculture")
    if "dev_vT7" in sys.modules: del sys.modules["dev_vT7"]
    import dev_vT7; return dev_vT7
print("%-26s | %-14s %-13s | d1h1单位 d0h23钱 | 终局 我/对 | 闸触发" % ("候选", "对手", "席"))
for open_mode in ("pump", "buy5", "shiji"):
    for guard in ("0", "1"):
        M = load(open_mode, guard)
        for nm, P in tapes.items():
            opp_seat = int(P["seat"]); my = 1 - opp_seat; T = P["tape"]
            g = kagsim.Game(int(P["seed"])); u25 = None; m23 = None
            for t in range(719):
                o = g.observe(my); a = M.agent(o); b = T[t] if t < len(T) else {"farmer": ["PASS"], "hands": [], "market": []}
                g.step(a, b) if my == 0 else g.step(b, a)
                if t == 23: m23 = g.observe(my)["farms"][my]["money"]
                if t == 24: u25 = len(g.observe(my)["private"]["inventories"])
            f = g.observe(0)["farms"]
            print("%-26s | %-14s 我席%d(对%s) | u%d %5.0f | %7.0f / %7.0f | %s" % ("OPEN=%s guard=%s" % (open_mode, guard), P["name"][:14], my, "泵" if nm != "108793594_s0" else "Shiji", u25, m23, f[my]["money"], f[opp_seat]["money"], M._state.get("cg_hits", 0)))
