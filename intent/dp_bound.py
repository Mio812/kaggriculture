# -*- coding: utf-8 -*-
# 市场层增益上界(神谕):同一局(路线 vs 带壳镜像)里, 用该局真实的入仓流/持仓上限/对手卖出流, 比较三种卖法在精确模型里的收入:
#   plain 路线原卖法 / lead8(vT7d 的实际卖出流) / DP(持仓≤路线, 对手流=神谕)。用法: SEEDS=.. python intent/dp_bound.py
import os, sys, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import sell_dp as SD, market_exact as MX
os.environ.setdefault('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json')
AG = '/mnt/d/kaggle/kaggriculture/dev_vT7.py'
OPP = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '2', 'VT7_LEAD_XDRAIN': '1'}
L8 = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}


def model_rev(item, t0, inv0, sold, opp, drains, both=False):
    """精确模型里逐步结算;both=True 时同时返回对手收入(同序号交错口径)。"""
    pt = SD.ptab(item); I = inv0; r = 0; ro = 0
    for t in range(t0, SD.LAST + 1):
        s = sold.get(t, 0); o = opp.get(t, 0)
        if o:
            r += pt.rev_inter(I, s, o)
            if both: ro += pt.rev_inter(I, o, s)      # 对称口径(近似:同步交错下对手的实现价)
        else:
            r += int(pt.rev_solo(I, s))
        I += s + o - drains[t]
    return (r, ro) if both else r


for seed in [int(x) for x in os.environ.get('SEEDS', '1000003,2000003,3000003').split(',')]:
    P = SD.extract_streams(AG, {}, seed, opp_env=OPP)                    # 裸路线 vs 带壳镜像(表路线由店序定)
    Q = SD.extract_streams(AG, L8, seed, opp_env=OPP)                    # vT7d(lead8) vs 同一对手
    t0 = 144; shops = P['obs'][t0]['shops']
    tot = {'plain': 0, 'lead8': 0, 'dp': 0}
    rows = []
    for it in SD.DP_ITEMS:
        drains = {t: MX.drain_at(it, t, shops) for t in range(t0, SD.LAST + 1)}
        inv0 = P['obs'][t0]['inv'][it]; stock0 = P['shed'][t0].get(it, 0)
        opp = P['opp_orders'][it]                                        # 神谕:对手该局实际挂单(≈成交)
        r_plain = model_rev(it, t0, inv0, P['sold'][it], opp, drains)
        r_l8 = model_rev(it, t0, Q['obs'][t0]['inv'][it], Q['sold'][it], Q['opp_orders'][it], drains)
        hold = P['hold'][it]
        # DP:持仓 ≤ 路线持仓
        import numpy as np
        sched, val = SD.solve(it, t0, inv0, stock0, P['arrivals'][it], opp, drains)
        # 带持仓约束的 DP 用 dev_vT8 的求解器
        import importlib.util
        spec = importlib.util.spec_from_file_location('v8', '/mnt/d/kaggle/kaggriculture/dev_vT8.py'); os.environ['STREAMS_FILE'] = '/mnt/d/kaggle/data/index/vt8_streams.json'
        v8 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v8)
        sched_h = v8._solve(it, t0, inv0, stock0, P['arrivals'][it], opp, drains, hold)
        r_dp = model_rev(it, t0, inv0, sched_h, opp, drains)
        tot['plain'] += r_plain; tot['lead8'] += r_l8; tot['dp'] += r_dp
        rows.append('  %-11s 入仓 %4d  plain %6d  lead8 %6d (%+5d)  DP(持仓≤路线) %6d (%+5d)  DP 无约束 %6d' % (it, sum(P['arrivals'][it].values()) + stock0, r_plain, r_l8, r_l8 - r_plain, r_dp, r_dp - r_plain, val))
    print('seed %d 店序 %s 路线钱 plain %.0f(对手 %.0f) lead8 %.0f(对手 %.0f) | 模型收入合计 plain %d lead8 %d DP %d' % (seed, shops, P['money'], P['opp_money'], Q['money'], Q['opp_money'], tot['plain'], tot['lead8'], tot['dp']))
    print('\n'.join(rows))
