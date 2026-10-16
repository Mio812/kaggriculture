# 读 planner_proto_v2 JSON 的 telemetry, 把「对手收入变化」分解为量效应与价效应(一阶): 
#   ΔRev = Σ_item p̄_item·Δq_item (量效应, 用 plain 局的平均实现价) + 余项 (价效应)。
# p̄_item 不可直接得(telemetry 只有总收入), 用 plain 局总收入按品类销量 × 参考价权重分摊; 参考价 = 引擎基价表(MECHANICS)。
import json, sys, glob
REF = {'WHEAT': 25, 'CARROT': 35, 'TOMATO': 60, 'STRAWBERRY': 120, 'MELON': 250, 'EGG': 50, 'MILK': 160, 'WOOL': 200, 'FERTILIZER': 100}   # 引擎 MARKET_PARAMS base(kaggriculture.py:41-50), 仅作分摊权重
def decomp(t0, t1):
    # t0 = plain 局某方 telemetry, t1 = 规划局同方 telemetry
    q0, q1 = t0['sold_by_item'], t1['sold_by_item']
    w = {k: q0[k] * REF[k] for k in q0}; W = sum(w.values()) or 1.0
    pbar = {k: (t0['sell_revenue'] * w[k] / W / q0[k]) if q0[k] else REF[k] for k in q0}   # 分摊出的 plain 实现价
    vol = sum(pbar[k] * (q1[k] - q0[k]) for k in q0)
    drev = t1['sell_revenue'] - t0['sell_revenue']
    return drev, vol, drev - vol, pbar
for f in sys.argv[1:] or sorted(glob.glob('/mnt/d/kaggle/data/search/planner_proto_v2_W1_*h168_pwin_s4*_t0_*.json')):
    j = json.load(open(f))
    if not j or 'telemetry' not in j[0] or not j[0]['telemetry']: print('no telemetry:', f); continue
    print('==', f.split('planner_proto_')[1])
    for r in j:
        te = r['telemetry']; me0, op0 = te['plain']; me1, op1 = te['planned']
        print(' seed', r['seed'], ' 钱差 plain %.0f → 规划 %.0f' % (r['base'][0] - r['base'][1], r['planned'][0] - r['planned'][1]))
        for who, a, b in (('我方', me0, me1), ('对手', op0, op1)):
            drev, vol, price, pbar = decomp(a, b)
            dq = {k: b['sold_by_item'][k] - a['sold_by_item'][k] for k in a['sold_by_item'] if b['sold_by_item'][k] != a['sold_by_item'][k]}
            dprod = {k: b['produced_by_item'][k] - a['produced_by_item'][k] for k in a['produced_by_item'] if b['produced_by_item'][k] != a['produced_by_item'][k]}
            print('   %s ΔRev %+7.0f = 量 %+7.0f + 价 %+7.0f | 支出 Δ%+.0f | 丢弃 %d→%d | Δ销量 %s | Δ产量 %s' % (who, drev, vol, price, b['total_spend'] - a['total_spend'], a['shed_discarded_units'], b['shed_discarded_units'], dq, dprod))
