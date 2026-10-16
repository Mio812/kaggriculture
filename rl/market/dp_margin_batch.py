# -*- coding: utf-8 -*-
# 市场层上界 · 128 局配对(0923, USER 审计:「3 局没有 SE, 步骤 1 还没做完」):
#   每个种子同一局(同店序/同对手带/同入仓流)只改卖单排程 ⇒ 配对差 = DP − lead8, 报 均值/配对 SD/SE/t。
#   四种卖法的钱差(我方实现收入 − 对手实现收入, 精确逐步结算):plain / lead8(现役外壳) / DP-rev(旧目标) / DP-exact(逐步钱差目标)
#   用法: N=128 NPROC=8 [SEED0=3300001] python intent/dp_margin_batch.py     (逐局落盘 analysis/dp_margin/, 可续跑)
import os, sys, json, glob, collections, multiprocessing as mp, time, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')   # 共享件: sell_dp(DP 求解器) / market_exact(价格函数); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
os.environ.setdefault('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json')
N = int(os.environ.get('N', '128')); NPROC = int(os.environ.get('NPROC', '8')); SEED0 = int(os.environ.get('SEED0', '3300001')); T0 = int(os.environ.get('T0', '144'))
BELIEF = os.environ.get('BELIEF', '0') == '1'; BELIEF_EPS = [float(x) for x in os.environ.get('BELIEF_EPS', '-0.2,0.2').split(',')]
OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/analysis/rl/dp_margin'); os.makedirs(OUT, exist_ok=True)
AG = os.environ.get('DP_AG', '/mnt/d/kaggle/kaggriculture/dev_vT7.py')          # 被测身体(默认 dev_vT7;现役口径设成 dev/sub_vT7h17_tet.py)
OPP_AG = os.environ.get('DP_OPP_AG', '') or None                                # 对手身体(默认同一文件)
BASE = os.environ.get('DP_BASE', 'lead8')                                       # 配对差的基准: lead8(我方外壳) 或 plain(身体自带卖法 = 现役真实基准)
OPP = json.loads(os.environ['DP_OPP_ENV']) if os.environ.get('DP_OPP_ENV') else {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '2', 'VT7_LEAD_XDRAIN': '1'}
L8 = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
ENV = json.loads(os.environ['DP_ENV']) if os.environ.get('DP_ENV') else {}


def one(seed):
    f = '%s/%d.json' % (OUT, seed)
    if os.path.exists(f): return f
    import sell_dp as SD, market_exact as MX
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/rl/market')
    from dp_margin import settle
    t0 = time.time()
    P = SD.extract_streams(AG, ENV, seed, opp_env=OPP, opp_path=OPP_AG)
    Q = SD.extract_streams(AG, L8, seed, opp_env=OPP, opp_path=OPP_AG) if BASE == 'lead8' else None
    shops = P['obs'][T0]['shops']; tot = collections.Counter(); per = {}
    for it in SD.DP_ITEMS:
        drains = {t: MX.drain_at(it, t, shops) for t in range(T0, SD.LAST + 1)}
        inv0 = P['obs'][T0]['inv'][it]; stock0 = P['shed'][T0].get(it, 0); opp = P['opp_orders'][it]
        r_p, o_p = settle(it, T0, inv0, P['sold'][it], opp, drains)
        res = {'plain': (r_p, o_p)}
        if Q is not None:
            res['lead8'] = settle(it, T0, Q['obs'][T0]['inv'][it], Q['sold'][it], Q['opp_orders'][it], drains)
        for tag, supp in (('dp_rev', 0), ('dp_exact', 2)):
            os.environ['DP_SUPP'] = str(supp)
            import importlib; importlib.reload(SD)
            sched, _ = SD.solve(it, T0, inv0, stock0, P['arrivals'][it], opp, drains)
            res[tag] = settle(it, T0, inv0, sched, opp, drains)
        if BELIEF:                       # 信念误差: DP 以「被缩放的对手供给」求解, 但用【真实】供给结算 ⇒ 步骤 2 衰减的直接度量
            os.environ['DP_SUPP'] = '2'
            import importlib; importlib.reload(SD)
            for eps in BELIEF_EPS:
                opp_b = {k: max(0, int(round(v * (1 + eps)))) for k, v in opp.items()}
                sched_b, _ = SD.solve(it, T0, inv0, stock0, P['arrivals'][it], opp_b, drains)
                res['belief%+d' % int(eps * 100)] = settle(it, T0, inv0, sched_b, opp, drains)
        per[it] = {k: (v[0] - v[1]) for k, v in res.items()}
        for k, v in res.items(): tot[k + '_me'] += v[0]; tot[k + '_op'] += v[1]
    rec = {'seed': seed, 'shops': shops, 'per_item': per, 'secs': round(time.time() - t0, 1),
           'margin': {k: tot[k + '_me'] - tot[k + '_op'] for k in set(x.rsplit('_', 1)[0] for x in tot)}}
    json.dump(rec, open(f, 'w')); return f


if __name__ == '__main__':
    seeds = [SEED0 + i for i in range(N)]
    todo = [s for s in seeds if not os.path.exists('%s/%d.json' % (OUT, s))]
    print('DP 上界 128 局配对: 待跑 %d / %d' % (len(todo), len(seeds)), flush=True); t0 = time.time()
    if todo:
        with mp.Pool(NPROC, maxtasksperchild=2) as pool:
            for i, _ in enumerate(pool.imap_unordered(one, todo, chunksize=1)):
                if (i + 1) % 10 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(todo), time.time() - t0), flush=True)
    rec = [json.load(open('%s/%d.json' % (OUT, s))) for s in seeds if os.path.exists('%s/%d.json' % (OUT, s))]
    if not rec: sys.exit(0)
    print('==== %d 局(配对: 同局同对手, 只改卖单排程)' % len(rec))
    keys = [k for k in ('plain', 'lead8', 'dp_rev', 'dp_exact') + tuple(sorted(x for x in rec[0]['margin'] if x.startswith('belief'))) if k in rec[0]['margin']]
    for k in keys:
        v = [r['margin'][k] for r in rec]
        print('  %-9s 钱差 均 %+7.0f  中位 %+7.0f  SD %6.0f' % (k, st.mean(v), st.median(v), st.pstdev(v)))
    for k in [x for x in keys if x != BASE]:
        d = [r['margin'][k] - r['margin'][BASE] for r in rec]
        m = st.mean(d); sd = st.pstdev(d); se = sd / len(d) ** 0.5
        print(('  【配对差 %s − ' + BASE + '】均 %+.0f  配对SD %.0f  SE %.0f  t %.2f  | 正 %d/%d  中位 %+.0f') % (
            k, m, sd, se, m / se if se else 0, sum(1 for x in d if x > 0), len(d), st.median(d)))
    pi = collections.defaultdict(list)
    for r in rec:
        for it, v in r['per_item'].items(): pi[it].append(v['dp_exact'] - v[BASE])
    print(('  按品类(DP-exact − ' + BASE + ' 配对差): ') + ' | '.join('%s %+.0f' % (it, st.mean(v)) for it, v in sorted(pi.items(), key=lambda kv: -st.mean(kv[1]))))
