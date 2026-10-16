# -*- coding: utf-8 -*-
# 市场层上界 · 钱差口径(0923, USER 审计:「DP 最大化我方收入 = 优化了错的标量」):
#   同一局的真实入仓流 / 持仓 / 对手供给流(神谕), 在精确市场模型里比较四种卖法的【钱差】= 我方收入 − 对手收入:
#     plain(路线自带) · lead8(现役外壳) · DP-rev(旧目标: 只最大化我方收入) · DP-margin(新目标: 我方收入 + 对手剩余量 × 边际降价)
#   对手是录带 ⇒ 供给量固定、只有实现价被我们压低, 所以压制项可精确计入。
#   用法: SEEDS=1000003,2000003,3000003 [T0=144] python intent/dp_margin.py
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')   # 共享件: sell_dp(DP 求解器) / market_exact(价格函数); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import sell_dp as SD, market_exact as MX
AG = '/mnt/d/kaggle/kaggriculture/dev_vT7.py'
OPP = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '2', 'VT7_LEAD_XDRAIN': '1'}
L8 = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
T0 = int(os.environ.get('T0', '144'))
os.environ.setdefault('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json')


def settle(item, t0, inv0, mine, opp, drains):
    """逐步精确结算, 返回 (我方收入, 对手收入)。同步同序号交错: 双方各报一件轮流抬库存。"""
    pt = SD.ptab(item); I = inv0; r = 0; ro = 0
    for t in range(t0, SD.LAST + 1):
        s = int(mine.get(t, 0)); o = int(opp.get(t, 0))
        if s and o:
            me, op = s, o
            while me > 0 or op > 0:
                if me > 0:
                    p = MX.price(item, I); r += p; me -= 1; I += (p > 1)
                if op > 0:
                    p = MX.price(item, I); ro += p; op -= 1; I += (p > 1)
        elif s:
            r += int(pt.rev_solo(I, s)); I += s
        elif o:
            ro += int(pt.rev_solo(I, o)); I += o
        I -= drains[t]
    return r, ro


def dp_sched(item, t0, inv0, stock0, arrivals, opp, drains, supp):
    os.environ['DP_SUPP'] = str(supp)
    import importlib; importlib.reload(SD)
    sched, val = SD.solve(item, t0, inv0, stock0, arrivals, opp, drains)
    return sched


if __name__ == '__main__':
    seeds = [int(x) for x in os.environ.get('SEEDS', '1000003,2000003,3000003').split(',')]
    agg = collections.Counter()
    for seed in seeds:
        P = SD.extract_streams(AG, {}, seed, opp_env=OPP)
        Q = SD.extract_streams(AG, L8, seed, opp_env=OPP)
        shops = P['obs'][T0]['shops']; rows = []
        tot = collections.Counter()
        for it in SD.DP_ITEMS:
            drains = {t: MX.drain_at(it, t, shops) for t in range(T0, SD.LAST + 1)}
            inv0 = P['obs'][T0]['inv'][it]; stock0 = P['shed'][T0].get(it, 0); opp = P['opp_orders'][it]
            r_p, o_p = settle(it, T0, inv0, P['sold'][it], opp, drains)
            r_l, o_l = settle(it, T0, Q['obs'][T0]['inv'][it], Q['sold'][it], Q['opp_orders'][it], drains)
            s0 = dp_sched(it, T0, inv0, stock0, P['arrivals'][it], opp, drains, 0); r_0, o_0 = settle(it, T0, inv0, s0, opp, drains)
            s1 = dp_sched(it, T0, inv0, stock0, P['arrivals'][it], opp, drains, 1); r_1, o_1 = settle(it, T0, inv0, s1, opp, drains)
            s2 = dp_sched(it, T0, inv0, stock0, P['arrivals'][it], opp, drains, 2); r_2, o_2 = settle(it, T0, inv0, s2, opp, drains)
            for k, (a, b) in (('plain', (r_p, o_p)), ('lead8', (r_l, o_l)), ('dp_rev', (r_0, o_0)), ('dp_mgn', (r_1, o_1)), ('dp_exact', (r_2, o_2))):
                tot[k + '_me'] += a; tot[k + '_op'] += b
            rows.append('  %-11s 钱差: plain %+7d  lead8 %+7d  DP-rev %+7d  DP-近似压制 %+7d  DP-精确钱差 %+7d   (我方 %6d→%6d, 对手 %6d→%6d)' % (
                it, r_p - o_p, r_l - o_l, r_0 - o_0, r_1 - o_1, r_2 - o_2, r_p, r_2, o_p, o_2))
        print('seed %d 店序 %s' % (seed, shops))
        print('\n'.join(rows))
        print('  合计钱差: plain %+7d | lead8 %+7d | DP-rev %+7d | DP-近似 %+7d | DP-精确 %+7d   (精确 − lead8 = %+d)' % (
            tot['plain_me'] - tot['plain_op'], tot['lead8_me'] - tot['lead8_op'], tot['dp_rev_me'] - tot['dp_rev_op'], tot['dp_mgn_me'] - tot['dp_mgn_op'], tot['dp_exact_me'] - tot['dp_exact_op'],
            (tot['dp_exact_me'] - tot['dp_exact_op']) - (tot['lead8_me'] - tot['lead8_op'])), flush=True)
        for k in tot: agg[k] += tot[k]
    n = len(seeds)
    print('==== %d 局均值 钱差: plain %+.0f | lead8 %+.0f | DP-rev %+.0f | DP-近似 %+.0f | DP-精确 %+.0f' % (
        n, (agg['plain_me'] - agg['plain_op']) / n, (agg['lead8_me'] - agg['lead8_op']) / n, (agg['dp_rev_me'] - agg['dp_rev_op']) / n, (agg['dp_mgn_me'] - agg['dp_mgn_op']) / n, (agg['dp_exact_me'] - agg['dp_exact_op']) / n))
    print('     上界增量(vs lead8): DP-rev %+.0f/局 | DP-近似 %+.0f/局 | DP-精确 %+.0f/局' % (
        ((agg['dp_rev_me'] - agg['dp_rev_op']) - (agg['lead8_me'] - agg['lead8_op'])) / n, ((agg['dp_mgn_me'] - agg['dp_mgn_op']) - (agg['lead8_me'] - agg['lead8_op'])) / n, ((agg['dp_exact_me'] - agg['dp_exact_op']) - (agg['lead8_me'] - agg['lead8_op'])) / n))
