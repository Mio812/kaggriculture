# -*- coding: utf-8 -*-
# 本体 E1 逐小时追踪:编译器跑到第 DAY 天, 逐小时打印 每单位(位置/背包产品/动作)、仓存(奶/毛/麦/肥)、市场单。用法: RID=0 DAY=8 python intent/compiler_trace.py
import os, sys, json, array, collections
sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/engine"); import kglite, compiler
os.environ.setdefault("KG_CAPI_SO", "/home/mio/kaggriculture/engine_build/kg_capi.so"); lib, C = kglite.load(); assert lib
RID = int(os.environ.get("RID", "0")); DAY = int(os.environ.get("DAY", "8")); plan = json.load(open("/mnt/d/kaggle/data/index/plan_route%d.json" % RID))
comp = compiler.Compiler(plan, kglite, C)
# 复制 run() 的循环, 但在 DAY 这天逐小时打印
kl = kglite; L = kl.Lite(1000003); REC = C["REC"]; PASS_REC = kl.encode_tape([compiler.PASS], 1, C); queues = {}
for t in range((DAY + 1) * 24):
    S = L.observe_flat(); st = compiler.State(S, C, 0); day = t // 24; h = t % 24
    if h == 0: queues = {}
    if h == 2: queues = {}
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
    cnt = collections.Counter()
    for i, act in enumerate(units):
        if act[0] == "PLANT":
            cnt[act[1]] += 1
            if cnt[act[1]] > st.seeds(act[1]): units[i] = ["PASS"]; queues[i] = []
    mk = comp.market(st, day, h)
    if day == DAY:
        desc = []
        for u in range(st.nu):
            pr = st.products(u); q = queues.get(u, []); task = "%s%s" % (q[0][0][:4], q[0][1]) if q else "-"
            desc.append("u%d@%d,%d%s %s>%s" % (u, st.pos[u][0], st.pos[u][1], ("[" + ",".join("%s%d" % (k[:2], v) for k, v in pr.items()) + "]") if pr else "", task, units[u][0][:5] + (str(units[u][1])[:3] if len(units[u]) > 1 else "")))
        print("h%02d 钱%5.0f 仓 麦%d 奶%d 毛%d 肥%d 未喂%d | %s | 市场 %s" % (h, st.money, st.shed("WHEAT"), st.shed("MILK"), st.shed("WOOL"), st.shed("FERTILIZER"), st.n_unfed(), " ".join(desc), mk))
    a = {"farmer": units[0] if units else ["PASS"], "hands": units[1:], "market": mk}
    tel0 = L.telemetry(0); L.step_rec(kl.encode_tape([a], 1, C), PASS_REC); tel1 = L.telemetry(0)
    for key, op in (("refused_land", "BUY_LAND"), ("refused_animal", "BUY_ANIMAL"), ("refused_seed", "BUY_SEED"), ("refused_product", "BUY_PRODUCT"), ("refused_hire", "HIRE")):
        dd = tel1[key] - tel0[key]
        if dd <= 0: continue
        for m in mk:
            if m[0] != op: continue
            if op in ("HIRE", "BUY_LAND"): comp.retry.append([op]); dd -= 1
            else: k = min(dd, int(m[2])); comp.retry.append([op, m[1], k]); dd -= k
            if dd <= 0: break
