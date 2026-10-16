# -*- coding: utf-8 -*-
# 半活体评估 第一步(0914):量「录带对手在我方局里还剩多少本事」——每条精英录带在 FIX_SHOPS 下:
#   (a) 原局 bank;(b) 对 PASS(无竞争)的钱;(c) 对我方 agent(sub_vT7j1c)的钱;(d) 它原局对手的 bank。
#   保真度 = (c)/(a):若 ≪ 1 且 (b) ≈ (a), 说明录带在市场层不会反应(我方供给压价), 需要半活体市场层;若 (b) 也 ≪ (a) 说明生产层就已错位。
import os, sys, json, glob, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
AG = os.environ.get('AGENT', '/home/mio/kaggriculture/dev/sub_vT7j1c_tet.py'); A = GA.load_agent(AG, 'fid')
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
files = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite/*.json'))
N = int(os.environ.get('N', '60')); rows = []; t0 = time.time()
for f in files[:N]:
    P = json.load(open(f)); T = P['tape']; sp = int(P['seat']); seed = int(P['seed']); shops = [(x[1] if isinstance(x, (list, tuple)) else x) for x in (P.get('shops') or [])]
    kagsim.set_shop_schedule(shops if len(shops) >= 8 else [])
    # (b) 对 PASS
    g = kagsim.Game(seed)
    for t in range(719): g.step(T[t] if sp == 0 else PASS, PASS if sp == 0 else T[t])
    b = g.observe(sp)['farms'][sp]['money']
    # (c) 对我方 agent
    g = kagsim.Game(seed)
    for t in range(719):
        o = g.observe(1 - sp)
        try: act = A.agent(o)
        except Exception: act = dict(PASS)
        if sp == 0: g.step(T[t], act)
        else: g.step(act, T[t])
    f2 = g.observe(0)['farms']; c = f2[sp]['money']; me = f2[1 - sp]['money']
    kagsim.set_shop_schedule([])
    rows.append((os.path.basename(f)[:12], P.get('name', '')[:10], P.get('bank'), P.get('opp_bank'), b, c, me))
    print('%s %-10s 原局 %6.0f(对手 %6.0f) | 对PASS %6.0f | 对我方 %6.0f(我 %6.0f) | 保真 c/a %.2f  b/a %.2f' % (rows[-1] + (c / P['bank'], b / P['bank'])), flush=True)
n = len(rows)
print('%d 条 [%.0fs]: 均 原局 %.0f | 对PASS %.0f (%.2f×) | 对我方 %.0f (%.2f×) | 我方均 %.0f | 我方胜 %d/%d' % (n, time.time() - t0, sum(r[2] for r in rows) / n, sum(r[4] for r in rows) / n, sum(r[4] for r in rows) / sum(r[2] for r in rows), sum(r[5] for r in rows) / n, sum(r[5] for r in rows) / sum(r[2] for r in rows), sum(r[6] for r in rows) / n, sum(1 for r in rows if r[6] > r[5]), n))
