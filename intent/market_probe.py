# -*- coding: utf-8 -*-
# 市场单探针:把编译器跑到第 DAY 天第 HOUR 小时, 在同一状态上试不同的市场单列表, 看钱/仓的变化(排查「卖单没执行」)。
import os, sys, json, array, collections
sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/engine"); import kglite, compiler
os.environ.setdefault("KG_CAPI_SO", "/home/mio/kaggriculture/engine_build/kg_capi.so"); lib, C = kglite.load(); assert lib
RID = int(os.environ.get("RID", "0")); DAY = int(os.environ.get("DAY", "8")); HOUR = int(os.environ.get("HOUR", "5")); plan = json.load(open("/mnt/d/kaggle/data/index/plan_route%d.json" % RID))
comp = compiler.Compiler(plan, kglite, C); kl = kglite; L = kl.Lite(1000003); PASS_REC = kl.encode_tape([compiler.PASS], 1, C); queues = {}
T = DAY * 24 + HOUR; units_at = None; mk_at = None
for t in range(T + 1):
    S = L.observe_flat(); st = compiler.State(S, C, 0); day = t // 24; h = t % 24
    if h in (0, 2): queues = {}
    comp.assign(st, day, h, queues, t)
    unfed = st.n_unfed() > 0; need_fert = comp._cache[1] is not None and any(task[0] == "FERTILIZE" for task in comp._cache[1])
    units = []
    for u in range(st.nu):
        act = None
        if day > 0 and st.pos[u] in compiler.CORE and comp.carry_value(st, u, day, unfed, need_fert) > 0: act = ["DROP"]; queues[u] = [q for q in queues.get(u, []) if q[0] != "DROP"]
        if act is None: act = comp.unit_act(st, u, queues.get(u, []), day)
        if act is None:
            queues[u] = []; comp.assign(st, day, h, queues, t); act = comp.unit_act(st, u, queues.get(u, []), day) or ["PASS"]
        units.append(act)
    mk = comp.market(st, day, h)
    if t == T: units_at = units; mk_at = mk; snap = array.array("d", S); break
    a = {"farmer": units[0], "hands": units[1:], "market": mk}
    L.step_rec(kl.encode_tape([a], 1, C), PASS_REC)
print("状态 d%d h%d 钱 %.0f 仓奶 %d 仓麦 %d | 单位动作 %s | 编译器市场单 %s" % (DAY, HOUR, st.money, st.shed("MILK"), st.shed("WHEAT"), units_at, mk_at))
def trial(name, market, units=None):
    L.set_flat(snap); a = {"farmer": (units or units_at)[0], "hands": (units or units_at)[1:], "market": market}
    tel0 = L.telemetry(0); L.step_rec(kl.encode_tape([a], 1, C), PASS_REC); tel1 = L.telemetry(0); S2 = L.observe_flat(); s2 = compiler.State(S2, C, 0)
    print("  %-28s 钱 %.0f → %.0f  仓奶 %d 仓麦 %d 仓羊 %d | 拒 畜%d 种%d 产品%d 死卖%d" % (name, st.money, s2.money, s2.shed("MILK"), s2.shed("WHEAT"), s2.shed("SHEEP"), tel1["refused_animal"] - tel0["refused_animal"], tel1["refused_seed"] - tel0["refused_seed"], tel1["refused_product"] - tel0["refused_product"], tel1["sell_dead"] - tel0["sell_dead"]))
trial("编译器原单", mk_at)
trial("只卖奶", [["SELL", "MILK", 6]])
trial("只卖奶(全 PASS 单位)", [["SELL", "MILK", 6]], [["PASS"]] * len(units_at))
trial("空单", [])
trial("卖奶+买麦", [["SELL", "MILK", 6], ["BUY_PRODUCT", "WHEAT", 5]])
