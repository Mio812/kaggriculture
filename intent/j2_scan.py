# -*- coding: utf-8 -*-
# J2 扫描(0914):全部天梯回放, T0=288(d12)真实状态 + 真对手 + 真店序, 比较 路线原样 vs 萝卜块变体(起始 d12/d15 × 1/2 人 × 施肥)的真值钱差。
import os, sys, json, glob
sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/engine"); import kglite, blocks
os.environ.setdefault("KG_CAPI_SO", "/home/mio/kaggriculture/engine_build/kg_capi.so"); lib, C = kglite.load(); assert lib
T0 = int(os.environ.get("T0", "288"))
V = json.load(open("/mnt/d/kaggle/data/index/routes_tetsutani_v4.json")); ROUTES = {int(k): v for k, v in V["routes"].items()}; TABLE = {tuple(k.split("|")): int(v) for k, v in V["table"].items()}
NOSW = set(V.get("noswitch") or []); END_STEP = int(V.get("endgame_step", 648)); END_ROUTE = int(V.get("endgame_route", 2))
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
PASS = {"farmer": ["PASS"], "hands": [], "market": []}
VARS = [("CARROT", 12, False, 2), ("CARROT", 12, True, 2), ("CARROT", 12, False, 1), ("CARROT", 12, True, 1), ("CARROT", 15, True, 1), ("CARROT", 15, True, 2)]
files = sorted(glob.glob("/mnt/d/kaggle/data/ladder_562*/1*.json")) + ["/mnt/d/download/108793594.json"]
tot = {"base": 0.0, "best": 0.0}; wins = {"base": 0, "best": 0}; n = 0; per = {v: 0.0 for v in VARS}; better = 0
for fn in files:
    j = json.load(open(fn)); st = j["steps"]; names = (j.get("info") or {}).get("TeamNames") or ["?", "?"]
    my = 1 if "Mio" in str(names[1]) else 0; op = 1 - my
    obs = st[T0][my]["observation"]; S_true = kglite.encode_state(obs, my, C, st[T0][op]["observation"].get("private"))
    shops_now = list(obs["town"]["unlocked_shops"]); true_shops = list(st[-1][my]["observation"]["town"]["unlocked_shops"])
    opp_tape = kglite.encode_tape([((st[t + 1][op].get("action")) or PASS) for t in range(719)], 719, C)
    rid = TABLE.get(tuple(shops_now[:2]), 0); T = full_route(rid)
    def truth(rec):
        kglite.set_shop_schedule(true_shops); L = kglite.Lite(1); L.set_flat(S_true, 0)
        a, b = (rec, opp_tape) if my == 0 else (opp_tape, rec)
        m0, m1, _ = L.rollout(a[T0 * C["REC"]:], b[T0 * C["REC"]:], 719 - T0); kglite.set_shop_schedule([])
        return (m0 - m1) if my == 0 else (m1 - m0)
    base = truth(kglite.encode_tape(T, 719, C)); vals = {}
    for v in VARS:
        crop, start, fert, nu = v
        acts, _ = blocks.compile_block(kglite, C, S_true, T0, T, opp_tape, my=my, crop=crop, start_day=start, fert=fert, shops=true_shops, n_units=nu)
        vals[v] = truth(kglite.encode_tape(acts, 719, C)); per[v] += vals[v] - base
    bv = max(vals, key=vals.get); best = max(base, vals[bv]); n += 1
    tot["base"] += base; tot["best"] += best; wins["base"] += base > 0; wins["best"] += best > 0; better += vals[bv] > base
    print("%s 席%d %s 原样 %+7.0f | 最佳块 %s %+7.0f (Δ %+6.0f) | 各变体 Δ %s" % (os.path.basename(fn)[:9], my, "/".join(x[:3] for x in true_shops), base, bv, vals[bv], vals[bv] - base, " ".join("%+.0f" % (vals[v] - base) for v in VARS)), flush=True)
print("%d 局: 原样均差 %+.0f 胜 %d | 逐局选最佳(含原样) %+.0f 胜 %d | 块优于原样 %d/%d | 各变体均 Δ: %s" % (n, tot["base"] / n, wins["base"], tot["best"] / n, wins["best"], better, n, " ".join("%s:%+.0f" % ("%s%d%s%du" % (v[0][:3], v[1], "F" if v[2] else "", v[3]), per[v] / n) for v in VARS)))
