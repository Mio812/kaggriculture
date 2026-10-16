# -*- coding: utf-8 -*-
# 本体 E1 基准:编译器按路线 RID 的计划单机执行 vs 该路线录带单机。**店序固定为路线原局的店序**(0915 起;店序随农场状态变, 不固定则钱数不可比)。
# 用法: RID=0 [VERBOSE=1] [BUNDLE=1] python intent/compiler_bench.py
import os, sys, json, time, collections
sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/engine"); import kglite, compiler
os.environ.setdefault("KG_CAPI_SO", "/home/mio/kaggriculture/engine_build/kg_capi.so"); lib, C = kglite.load(); assert lib
RID = int(os.environ.get("RID", "0")); VERB = int(os.environ.get("VERBOSE", "0")); BUNDLE = int(os.environ.get("BUNDLE", "1"))
PLAN_PATH = "/mnt/d/kaggle/data/index/plan_route%d.json" % RID; plan = json.load(open(PLAN_PATH))
if "shops" not in plan:                                                       # 路线原局店序(kagsim 重放一次, 缓存进计划文件)
    sys.path.insert(0, "/home/mio/kaggriculture/kaggriculture-cppsim"); import kagsim
    V = json.load(open("/mnt/d/kaggle/data/index/routes_tetsutani_v4.json")); R = {int(k): v for k, v in V["routes"].items()}
    NOSW = set(V.get("noswitch") or []); ES = int(V.get("endgame_step", 648)); ER = int(V.get("endgame_route", 2))
    T = R[RID] if (RID in NOSW or RID >= 13) else R[RID][:ES] + R[ER][ES:]; PASS = {"farmer": ["PASS"], "hands": [], "market": []}
    g = kagsim.Game(1000003)
    for t in range(719): g.step(T[t] if t < len(T) else PASS, PASS)
    plan["shops"] = list(g.observe(0)["town"]["unlocked_shops"]); json.dump(plan, open(PLAN_PATH, "w"))
SHOPS = plan["shops"]
ITIN = os.environ.get("ITIN", "")
LA = int(os.environ.get("LOOKAHEAD", "0"))
if LA:
    import compiler2
    CompilerCls = lambda *a, **kw: compiler2.Compiler2(*a, lookahead=LA, la_ratio=float(os.environ.get("LA_RATIO", "0.5")), la_last_hour=int(os.environ.get("LA_LAST", "18")), **kw)
elif int(os.environ.get("DAYPLAN", "0")):
    import compiler4
    def CompilerCls(*a, **kw):
        kw.pop("water_all", None)
        c4 = compiler4.Compiler4(*a, min_rate=float(os.environ.get("MIN_RATE", "3")), slack=int(os.environ.get("SLACK", "1")), two_opt=bool(int(os.environ.get("TWO_OPT", "1"))), cash_drop=float(os.environ.get("CASH_DROP", "300")), water_all=bool(int(os.environ.get("WATER_ALL", "0"))), drop_items=int(os.environ.get("DROP_ITEMS", "8")), must_first=bool(int(os.environ.get("MUST_FIRST", "0"))), split_rate=float(os.environ.get("SPLIT_RATE", "0")), pk_weight=float(os.environ.get("PK_WEIGHT", "3")), **kw)
        c4.replan_hours = set(int(x) for x in os.environ.get("REPLAN", "").split(",") if x)
        c4.trace_plan = int(os.environ.get("TRACE_PLAN", "-1")); c4.step_guard = bool(int(os.environ.get("STEP_GUARD", "1"))); c4.walk_cap = float(os.environ.get("WALK_CAP", "0")); c4.tour_log = [] if os.environ.get("TOUR_LOG") else None; c4.void_log = [] if os.environ.get("TOUR_LOG") else None; c4.planday_w = float(os.environ.get("PLANDAY_W", "0.5")); c4.market_plan = bool(int(os.environ.get("MARKET_PLAN", "0"))); c4.overflow_drop = int(os.environ.get("OVERFLOW_DROP", "0")); c4.final_chunk = bool(int(os.environ.get("FINAL_CHUNK", "0"))); c4.live_price = bool(int(os.environ.get("LIVE_PRICE", "1"))); c4.water_events = bool(int(os.environ.get("WATER_EVENTS", "1"))); c4.fert_grain = bool(int(os.environ.get("FERT_GRAIN", "0"))); c4.feed_price = bool(int(os.environ.get("FEED_PRICE", "1"))); c4.endgame_drop = bool(int(os.environ.get("ENDGAME_DROP", "1"))); c4.sell_hourly = bool(int(os.environ.get("SELL_HOURLY", "0"))); c4.fill_last = int(os.environ.get("FILL_LAST", "26"))
        return c4
elif ITIN:
    import compiler3
    CompilerCls = lambda *a, **kw: compiler3.Compiler3(*a, itin_path=ITIN, **kw)
else: CompilerCls = compiler.Compiler
t0 = time.time(); comp = CompilerCls(plan, kglite, C, bundle=bool(BUNDLE), zones=bool(int(os.environ.get("ZONES", "0"))), zone_pen=int(os.environ.get("ZONE_PEN", "6")), global_pairs=bool(int(os.environ.get("PAIRS", "0"))), chain=int(os.environ.get("CHAIN", "0")), water_all=bool(int(os.environ.get("WATER_ALL", "0"))), harvest_full=bool(int(os.environ.get("HARVEST_FULL", "0"))), vrp=bool(int(os.environ.get("VRP", "0"))), vrp_min_rate=float(os.environ.get("VRP_MIN_RATE", "4")), plant_urg=float(os.environ.get("PLANT_URG", "0")), chore_routes=bool(int(os.environ.get("CHORES", "0"))), drop_min=float(os.environ.get("DROP_MIN", "0"))); log = []; acts, m0, m1, tel = comp.run(1000003, shops=SHOPS, log=log, trace_day=int(os.environ.get("TRACE_DAY", "-1")))
print("编译器 单机钱 %.0f (录带 %.0f = %.1f%%)  [%.1fs] 店序固定=%s BUNDLE=%d LOOKAHEAD=%d %s" % (m0, plan["money_solo"], 100.0 * m0 / plan["money_solo"], time.time() - t0, [s[:5] for s in SHOPS], BUNDLE, LA, dict(getattr(comp, "pstats", getattr(comp, "la_stats", {})))))
prod = tel["produced"]; ref = plan["produced"]
print("产量 编译器/录带: " + "  ".join("%s %d/%d" % (k[:4], prod.get(k, 0), ref.get(k, 0)) for k in ("WHEAT", "CARROT", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")))
print("卖出 %s 收入 %.0f 支出 %.0f 拒 雇%d 种%d 畜%d 产品%d 地%d 死卖单%s 丢弃 %s" % ({k[:4]: int(v) for k, v in tel["sold"].items() if v}, tel["sell_revenue"], tel["total_spend"], tel["refused_hire"], tel["refused_seed"], tel["refused_animal"], tel["refused_product"], tel["refused_land"], tel.get("sell_dead", "?"), {k[:4]: int(v) for k, v in tel["discarded"].items() if v}))
cnt = collections.Counter(); daily = collections.Counter(); buys = collections.defaultdict(list)
for t, a in enumerate(acts):
    for u in [a["farmer"]] + list(a["hands"]):
        cnt[u[0]] += 1
        if u[0] != "PASS": daily[t // 24] += 1
    for m in a["market"]:
        if m[0] in ("BUY_LAND", "BUY_ANIMAL"): buys[t // 24].append("%s%s" % (m[0][4:8], ("+%s%d" % (m[1][:3], m[2])) if len(m) > 2 else ""))
print("动作分布:", dict(cnt.most_common(12)), "| FERTILIZE %d PLACE %d BUILD %d DIG %d" % (cnt["FERTILIZE"], cnt["PLACE"], cnt["BUILD_PASTURE"] + cnt["BUILD_COOP"], cnt["DIG"]))
print("每日动作 编译器:", dict(sorted(daily.items())))
print("每日动作 录带  :", {int(d): v["acts"] for d, v in plan["daily"].items()})
prev = None
for r in log:
    if VERB or r["day"] % 2 == 0 or r["day"] == 29:
        dsold = {k: v - (prev["sold"].get(k, 0) if prev else 0) for k, v in r["sold"].items() if v - (prev["sold"].get(k, 0) if prev else 0)} if prev else r["sold"]
        print("  d%02d 钱 %6d 地%d 作物 %s 畜 %s 草 %d 仓 %d %s | 昨卖 %s 昨收 %d 昨支 %d 丢 %s" % (r["day"], r["money"], r["quads"], r["crops"], r["animals"], r["weeds"], r["shed"], r["shedc"], dsold, r["rev"] - (prev["rev"] if prev else 0), r["spend"] - (prev["spend"] if prev else 0), r["disc"]))
    prev = r
print("跳过的种植事件(多事件到期只执行最晚)", comp.skipped_ev, "| 执行时作废的任务", dict(comp.skip_stats), "| 施肥(作物,龄):次数", dict(sorted(getattr(comp, "fert_stats", {}).items())))
pc = collections.defaultdict(collections.Counter)
for t, a in enumerate(acts):
    for u in [a["farmer"]] + list(a["hands"]):
        if u[0] == "PLANT": pc[u[1][:4]][t // 24] += 1
pe = collections.defaultdict(collections.Counter)
for k, ev in plan["plant"].items():
    for d, c in ev: pe[c[:4]][d] += 1
for c in ("WHEA", "STRA", "CARR"):
    print("种植/日 %s 编译器 %s" % (c, dict(sorted(pc[c].items()))))
    print("        %s 计划   %s" % (c, dict(sorted(pe[c].items()))))
pd = plan["daily"]; tot = lambda k: sum(v[k] for v in pd.values())
print("工时台账 编译器 vs 路线: 浇 %d/%d 喂 %d/%d 照 %d/%d 收肥 %d/%d 走 %d/%d PASS %d/%d 收 %d/? 种 %d/%d 卸 %d 取 %d 施 %d" % (cnt["WATER"], tot("water"), cnt["FEED"], tot("feed"), cnt["CARE"], tot("care"), cnt["COLLECT_FERTILIZER"], tot("collect"), cnt["NORTH"] + cnt["SOUTH"] + cnt["EAST"] + cnt["WEST"], plan["moves"], cnt["PASS"], plan["passes"], cnt["HARVEST"], cnt["PLANT"], sum(len(v) for v in plan["plant"].values()), cnt["DROP"], cnt["PICKUP"], cnt["FERTILIZE"]))
json.dump(acts, open("/mnt/d/kaggle/data/index/compiled_route%d%s.json" % (RID, "" if BUNDLE else "_nb"), "w"))
for c in ("WHEAT", "MELON", "CARROT", "STRAWBERRY"):
    hs = comp.harv_stats.get(c)
    if hs: print("收割统计 %-10s (龄,件):次数 %s | 均件 %.2f" % (c, dict(sorted(hs.items())), sum(a * n for (_, a), n in hs.items()) / sum(hs.values())))
pas = collections.Counter()
for t, a in enumerate(acts):
    for u in [a["farmer"]] + list(a["hands"]):
        if u[0] == "PASS": pas[t // 24] += 1
print("日终审计(h23): 日:没喂/没照料/没收肥/栏里没收件/增产窗没浇/空闲格/PASS小时")
print("  " + " ".join("%d:%d/%d/%d/%d/%d/%d+%d/%d s%d+%d" % (r["day"], r["audit"]["unfed"], r["audit"]["uncared"], r["audit"]["uncoll"], r["audit"]["unharv"], r["audit"]["win_dry"], r["audit"]["idle_task"], r["audit"]["idle"] - r["audit"]["idle_task"], pas[r["day"]], r["audit"]["seeds"], r["audit"]["seeds_s"]) for r in log if "audit" in r))
ph = collections.Counter()
for t, a in enumerate(acts):
    for u in [a["farmer"]] + list(a["hands"]):
        if u[0] == "PASS": ph[t % 24] += 1
print("PASS 按小时:", dict(sorted(ph.items())))

if getattr(comp, "tour_log", None):
    import statistics
    rows = [r for r in comp.tour_log if r[5] is not None and r[0] >= 10 and r[1] <= 2]
    sl = [(24 - r[1]) - (r[5] - r[1] + 1) for r in rows]          # 计划占满到日终时, 实际提前完成的小时数(负 = 没做完)
    est = [r[3] for r in rows]; done = [r[5] - r[1] + 1 for r in rows]
    print("整日路(d10+, h≤2 出发)%d 条: 计划时长均 %.1f, 实际用时均 %.1f, 提前完成均 %.1f 小时; 分布 %s" % (len(rows), statistics.mean(est), statistics.mean(done), statistics.mean(sl), {k: sl.count(k) for k in sorted(set(sl))}))

if getattr(comp, "void_log", None): print("WATER 作废样例(日,时,单位,格,作物,龄,件,队列后续):", comp.void_log)
