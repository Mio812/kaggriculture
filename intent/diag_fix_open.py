import sys, json
sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/intent"); sys.path.insert(0, "/mnt/d/kaggle/kaggriculture/ceiling_lab")
import daily_lp as DL
opp = json.load(open("/mnt/d/kaggle/data/index/lp/opp_prior_won_mean.json"))
fix = {"n": {("MELON", 0): 12.0, ("WHEAT", 0): 7.0}, "m": {("COW", 0): 2.0, ("SHEEP", 0): 2.0}}
S = DL.solve_daily(opp_daily=opp, objective="diff", start_day=0, cash0=3000.0, tiles0=24, eff=0.8, max_hands=12, fix_plan=fix, fix_days={0})
print("strict ok?", S.get("ok"), S.get("msg"))
if not S.get("ok"):
    D = DL.solve_daily(opp_daily=opp, objective="diff", start_day=0, cash0=3000.0, tiles0=24, eff=0.8, max_hands=12, fix_plan=fix, fix_days={0}, elastic=True, viol_only=True)
    v = D.get("viol", {}); print("violations:", sorted(v.items(), key=lambda kv: -kv[1])[:8])
