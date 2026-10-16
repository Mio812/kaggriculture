# -*- coding: utf-8 -*-
# 最佳应对卖单表(0914, USER:「价格是动态变化的, 要应对方案」):
#   逐品 DP:状态 (步 t, 累计已卖 c);库存 I_t = inv0 + c + 对手累计卖 − 排水累计;每步卖 s ≤ 手头库存;收益 = 精确锁步结算(对手同步同序号交错)。
#   输入流:arrivals[t](路线农场动作带来的入仓件数, 由 DROP 时单位背包重建), opp[t](对手供给先验), drains[t](已知店序)。
import os, sys, json, collections
import numpy as np
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import market_exact as MX
DP_ITEMS = ('MILK', 'WOOL', 'STRAWBERRY', 'EGG', 'MELON', 'CARROT', 'TOMATO')
LAST = 718
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
LO, HI = 4000, 16000            # 库存查表范围


class PriceTable:
    def __init__(self, item):
        self.item = item
        self.p = np.array([MX.price(item, i) for i in range(LO, HI)], dtype=np.int64)
        self.P = np.concatenate([[0], np.cumsum(self.p)])          # P[k] = sum p[LO..LO+k-1]
        one = np.where(self.p <= 1)[0]
        self.i1 = int(one[0]) if len(one) else len(self.p)         # 首个价=1 的偏移(之后卖不加库存)

    def rev_solo(self, I, s):
        """从库存 I 独卖 s 件的收入(向量化:I, s 可为数组)。"""
        k = np.asarray(I) - LO; s = np.asarray(s)
        kk = np.minimum(k + s, self.i1)
        return self.P[kk] - self.P[np.minimum(k, self.i1)] + np.maximum(0, k + s - np.maximum(k, self.i1))

    def px(self, I):
        """价格(向量化, 钳位到表内;超过价=1 区段返回 1)"""
        k = np.clip(np.asarray(I) - LO, 0, len(self.p) - 1)
        return self.p[k]

    def rev_inter(self, I, s, o):
        """同步同序号交错:我第 j 件报价 price(I + j + min(j, o))(价>1 时双方各加 1)。逐件循环(仅对手当步有卖时用)。"""
        out = 0; inv = I; me, op = s, o
        while me > 0:
            p = MX.price(self.item, inv); out += p; me -= 1; inv += (p > 1)
            if op > 0:
                p2 = MX.price(self.item, inv); op -= 1; inv += (p2 > 1)
        return out

    def rev_inter2(self, I, s, o):
        """同上, 但同时返回对手的实现收入(精确钱差目标用):双方轮流报价直到各自卖完。"""
        rm = 0; ro = 0; inv = I; me, op = s, o
        while me > 0 or op > 0:
            if me > 0:
                p = MX.price(self.item, inv); rm += p; me -= 1; inv += (p > 1)
            if op > 0:
                p = MX.price(self.item, inv); ro += p; op -= 1; inv += (p > 1)
        return rm, ro


_PT = {}
def ptab(item):
    if item not in _PT: _PT[item] = PriceTable(item)
    return _PT[item]


def solve(item, t0, inv0, stock0, arrivals, opp, drains, t_end=LAST):
    """返回 (schedule dict step->qty, value)。arrivals/opp/drains: dict step->qty(缺省 0)。"""
    T = t_end - t0 + 1
    A = np.array([arrivals.get(t0 + i, 0) for i in range(T)], dtype=np.int64)
    O = np.array([opp.get(t0 + i, 0) for i in range(T)], dtype=np.int64)
    D = np.array([drains.get(t0 + i, 0) for i in range(T)], dtype=np.int64)
    Acum = stock0 + np.cumsum(A)                                   # 到 t(含)可卖上限(未减已卖)
    # 第 i 步开盘库存(不含我方累计卖):对手第 j 步的卖与第 j 步排水都在 j 步之后生效
    base = inv0 + np.concatenate([[0], np.cumsum(O)[:-1]]) - np.concatenate([[0], np.cumsum(D)[:-1]])
    Amax = int(Acum[-1]); pt = ptab(item)
    # 0923(USER 审计):双方卖进同一市场 ⇒ 目标必须是【钱差】不是我方收入。
    #   我方在 t 卖 s 件把库存抬高 ⇒ 对手 t 之后的每一件都掉价;逐件电报求和 = Orem[t] × (p(I) − p(I+s))。
    #   羊毛刀锋实测:我方 142 件把净库存 −80→+62 ⇒ 对手 262 件从 $238 掉到 $1 ≈ −$62k, 正是这一项。
    SUPP = float(os.environ.get('DP_SUPP', '0'))   # 0=旧默认(只我方收入, 老车道 dp_bound/dev_vT8 用) 1=近似压制项(0923 判死 −3,084) 2=精确钱差(RL 车道用, rl/market/* 显式设 2)
    Orem = np.concatenate([np.cumsum(O[::-1])[::-1][1:], [0]])          # Orem[i] = 对手 i 之后(不含 i)的剩余供给
    V = np.zeros(Amax + 2, dtype=np.float64)                       # V_T(c) = 0
    choice = np.zeros((T, Amax + 1), dtype=np.int32)
    cs = np.arange(Amax + 1)
    for i in range(T - 1, -1, -1):
        xmax = Acum[i] - cs                                         # 手头库存(c 已卖)
        best = np.full(Amax + 1, -1e18); bs = np.zeros(Amax + 1, dtype=np.int32)
        smax = int(max(0, xmax.max()))
        if O[i] == 0:
            for s in range(0, smax + 1):
                ok = xmax >= s
                I_ = base[i] + cs
                supp = 0.0 if SUPP == 2 else ((SUPP * Orem[i] * (pt.px(I_) - pt.px(I_ + s))) if (SUPP and Orem[i] and s) else 0.0)   # SUPP=2: 本步对手不卖 ⇒ 对手收入 0, 无需近似项
                r = pt.rev_solo(I_, s) + supp + V[np.minimum(cs + s, Amax + 1)]
                upd = ok & (r > best); best[upd] = r[upd]; bs[upd] = s
        else:
            for c in range(Amax + 1):
                x = int(xmax[c])
                if x < 0: continue
                I = int(base[i] + c)
                for s in range(0, x + 1):
                    if SUPP == 2:                                  # 精确钱差目标: 逐步 (我方收入 − 对手实现收入), 对手供给量固定(录带)
                        rm, ro = pt.rev_inter2(I, s, int(O[i])); r = rm - ro + V[min(c + s, Amax + 1)]
                    else:
                        supp = (SUPP * Orem[i] * (int(pt.px(I)) - int(pt.px(I + s)))) if (SUPP and Orem[i] and s) else 0.0
                        r = pt.rev_inter(I, s, int(O[i])) + supp + V[min(c + s, Amax + 1)]
                    if r > best[c]: best[c] = r; bs[c] = s
        best[xmax < 0] = -1e18
        V = np.concatenate([best, [0.0]]); choice[i] = bs
    sched = {}; c = 0
    for i in range(T):
        s = int(choice[i][c])
        if s > 0: sched[t0 + i] = s
        c += s
    return sched, float(V[0])


def extract_streams(agent_path, env, seed, t_end=LAST, opp_env=None, opp_path=None):
    """单跑(对手全 PASS)重建每步【可卖入仓流】与实际卖出流:
       drops_t = 当步 DROP 单位背包(当步即可卖);sold_t = min(当步挂单, 仓+drops);日终自动入仓(end_of_day drop_inventories)= 仓差残差, 记到下一步可卖。"""
    import grand_arena as GA, kagsim
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    for k, v in env.items(): os.environ[k] = v
    a = GA.load_agent(agent_path, 'xs')
    opp = None
    if opp_env is not None:
        for k in list(os.environ):
            if k.startswith('VT7_'): os.environ.pop(k)
        for k, v in opp_env.items(): os.environ[k] = v
        opp = GA.load_agent(opp_path or agent_path, 'xo')
    g = kagsim.Game(int(seed)); opp_sold = {it: collections.defaultdict(int) for it in DP_ITEMS}
    arr = {it: collections.defaultdict(int) for it in DP_ITEMS}; sold = {it: collections.defaultdict(int) for it in DP_ITEMS}
    orders = {it: collections.defaultdict(int) for it in DP_ITEMS}; hold = {it: {} for it in DP_ITEMS}
    shed_hist = {}; obs_hist = {}; mism = 0
    for t in range(t_end + 1):
        o = g.observe(0); A = a.agent(o)
        shed = {k: int(v or 0) for k, v in (o['private']['shed'] or {}).items()}
        shed_hist[t] = shed; obs_hist[t] = {'inv': dict(o['market']['inventory']), 'shops': list(o['town']['unlocked_shops'])}
        units = [A.get('farmer') or ['PASS']] + list(A.get('hands') or [])
        invs = o['private'].get('inventories') or []
        drops = collections.defaultdict(int)
        for u, act in enumerate(units):
            if act and act[0] == 'DROP' and u < len(invs):
                for it, q in (invs[u] or {}).items():
                    if it in DP_ITEMS and q: drops[it] += int(q)
        for m in (A.get('market') or []):
            if m and len(m) > 2 and m[0] == 'SELL' and m[1] in DP_ITEMS: orders[m[1]][t] += int(m[2])
        if opp:
            o1 = g.observe(1); Bact = opp.agent(o1)
            shed1 = {k: int(v or 0) for k, v in (o1['private']['shed'] or {}).items()}
            invs1 = o1['private'].get('inventories') or []; units1 = [Bact.get('farmer') or ['PASS']] + list(Bact.get('hands') or [])
            drops1 = collections.defaultdict(int)
            for u, act in enumerate(units1):
                if act and act[0] == 'DROP' and u < len(invs1):
                    for it, q in (invs1[u] or {}).items():
                        if it in DP_ITEMS and q: drops1[it] += int(q)
            ord1 = collections.defaultdict(int)
            for m in (Bact.get('market') or []):
                if m and len(m) > 2 and m[0] == 'SELL' and m[1] in DP_ITEMS: ord1[m[1]] += int(m[2])
            for it in DP_ITEMS:
                q = min(ord1[it], shed1.get(it, 0) + drops1[it])
                if q > 0: opp_sold[it][t] += q                                   # 对手实际成交量(min(挂单, 可卖))
        else:
            Bact = PASS
        g.step(A, Bact)
        o2 = g.observe(0); shed2 = {k: int(v or 0) for k, v in (o2['private']['shed'] or {}).items()}
        for it in DP_ITEMS:
            avail = shed.get(it, 0) + drops[it]
            s_t = min(orders[it][t], avail); sold[it][t] = s_t; hold[it][t] = avail - s_t
            arr[it][t] += drops[it]
            resid = shed2.get(it, 0) - (avail - s_t)            # 市场后到下一观测之间的入仓(日终自动入仓)
            if resid > 0: arr[it][t + 1] += resid
            elif resid < 0: mism += 1
    return {'arrivals': {it: dict(arr[it]) for it in DP_ITEMS}, 'sold': {it: dict(sold[it]) for it in DP_ITEMS}, 'hold': hold, 'shed': shed_hist, 'obs': obs_hist,
            'money': g.observe(0)['farms'][0]['money'], 'opp_money': g.observe(0)['farms'][1]['money'], 'mismatch': mism, 'opp_orders': {it: dict(opp_sold[it]) for it in DP_ITEMS},
            'orders': {it: dict(orders[it]) for it in DP_ITEMS}}


if __name__ == '__main__':
    # 冒烟:路线 R 单跑重建入仓流, 对手先验 = 同路线 lead2 壳的卖出流, 求 d6 起最佳应对表并与路线自身卖法比收入(仅模型内)
    ROUTES_FILE = os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json'); os.environ['ROUTES_FILE'] = ROUTES_FILE
    AG = '/mnt/d/kaggle/kaggriculture/dev_vT7.py'; seed = int(os.environ.get('SEED', '1000003')); R = os.environ.get('R', '0')
    S = extract_streams(AG, {'VT7_FORCE_ROUTE': R}, seed)
    O = extract_streams(AG, {'VT7_FORCE_ROUTE': R, 'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '2', 'VT7_LEAD_XDRAIN': '1'}, seed)
    t0 = 144; shops = S['obs'][t0]['shops']
    print('seed %d 路线 %s 店序 %s;路线单跑终局钱 %.0f;仓差负残差 %d' % (seed, R, shops, S['money'], S['mismatch']))
    tot_route = tot_dp = 0
    for it in DP_ITEMS:
        arr = S['arrivals'][it]; opp = O['sold'][it]
        drains = {t: MX.drain_at(it, t, shops) for t in range(t0, LAST + 1)}
        inv0 = S['obs'][t0]['inv'][it]; stock0 = S['shed'][t0].get(it, 0)
        sched, val = solve(it, t0, inv0, stock0, arr, opp, drains)
        pt = ptab(it); I = inv0; r_route = 0
        for t in range(t0, LAST + 1):
            s = S['sold'][it].get(t, 0); o = opp.get(t, 0)
            r_route += pt.rev_inter(I, s, o) if o else int(pt.rev_solo(I, s)); I += s + o - drains[t]
        n_a = sum(arr.values()) + stock0
        print('%-11s 入仓 %4d  路线卖法收入 %7d  DP 收入 %7d (%+5.1f%%)  DP 批次 %d' % (it, n_a, r_route, val, 100.0 * (val - r_route) / max(1, r_route), len(sched)))
        tot_route += r_route; tot_dp += val
    print('合计 路线 %d  DP %d (%+.0f)' % (tot_route, tot_dp, tot_dp - tot_route))
