# -*- coding: utf-8 -*-
# 终值代理 v2:扩到 50+ 决策点, 并把切点压到【早/中期】(d8/d12/d15/d18)。
#
# 为什么砍掉 d22:v1 实测神谕跨候选极差随时间收缩(d12 4.3-12.2k -> d22 0.6-4.1k),
#   且 d22 时 rollout 视野本就与局末重叠 => 代理准不准在数学上无关紧要。
#   代理要证明的是【早期搜索树对局末后果完全盲】那一段的排序能力。
#
# 验收仍然只认【同状态跨候选】的序(within-state-ranking-rule);
# 本版补上按决策点聚类的显著性检验(配对不独立, 不能按 pair 数算 SE)。
import os, sys, json, glob, math, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import importlib.util as ilu
for p in ('/mnt/d/kaggle/kaggriculture/kaggriculture.py', '/home/mio/kaggriculture/kaggriculture.py'):
    if os.path.exists(p):
        _sp = ilu.spec_from_file_location('K', p)
        break
K = ilu.module_from_spec(_sp); _sp.loader.exec_module(K)
CROPS, ANIMALS = K.CROPS, K.ANIMALS

# 全部本地录带(ourband 23 + 干净池 29)。注意: 这里测的是【终值代理的排序能力】, 不选 agent,
# 因此不构成对真·留出集的污染(留出集的用途是 agent 级验收)。
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes*/*.json'))
SNAP_D = [6, 8, 10]
HZ = 48
PERT = [{}, {'straw_cap': 20}, {'melon_cap': 8}, {'cap_sheep': 6},
        {'wheat_cap': 40}, {'harv_full_k': 1.0}, {'cap_cow': 6}, {'hands_late': 8}]
KC = len(PERT)


def mprice(item, inv):
    return float(K.market_price(item, int(inv)))


def marginal_revenue(item, n, inv0):
    inv = int(inv0); tot = 0.0
    for _ in range(int(n)):
        q = mprice(item, inv); tot += q
        if q > 1: inv += 1
    return tot


def stock_of(obs):
    pr = obs.get('private') or {}
    s = collections.Counter(pr.get('shed') or {})
    for iv in (pr.get('inventories') or []):
        s.update(iv or {})
    return {k: v for k, v in s.items() if k in K.PRODUCTS and v}


def pipeline(tiles, day):
    out = collections.Counter()
    left_days = max(0, 29 - day)
    for row in tiles:
        for t in (row if isinstance(row, list) else [row]):
            if not isinstance(t, dict):
                continue
            if t.get('kind') == 'PLANT':
                c = t.get('crop')
                if c not in CROPS: continue
                cf = CROPS[c]
                out[c] += t.get('yield_units', 0) or 0
                age = day - (t.get('planted_day') or day)
                if cf.get('ongoing'):
                    iv = max(1, cf.get('yield_interval', 1) or 1)
                    fy = cf.get('first_yield_day', 0) or 0
                    fired = (1 + (age - fy) // iv) if age >= fy else 0
                    rem = max(0, (cf.get('max_yield', 0) or 0) - fired)
                    out[c] += min(rem, left_days // iv)
                else:
                    myd = cf.get('max_yield_day', 0) or 0
                    if age <= myd and left_days >= max(0, myd - age):
                        out[c] += max(0, (cf.get('max_yield', 1) or 1) - (t.get('yield_units', 0) or 0)) * 0.5
            elif t.get('animal'):
                a = ANIMALS.get(t['animal'])
                if not a: continue
                prod = a.get('product')
                if not prod: continue
                out[prod] += t.get('yield_units', 0) or 0
                iv = max(1, a.get('yield_interval', 1) or 1)
                out[prod] += left_days // iv
    return out


def proxies(obs, seat):
    fs = obs['farms']
    p0 = fs[seat]['money'] - fs[1 - seat]['money']
    minv = (obs.get('market') or {}).get('inventory') or {}
    mpx = (obs.get('market') or {}).get('prices') or {}
    day = obs.get('day', 0)
    P = collections.OrderedDict()
    P['P0 只算现金'] = p0
    st = stock_of(obs)
    P['P1 +库存@挂牌价'] = p0 + sum(n * float(mpx.get(k, 0) or 0) for k, n in st.items())
    p2 = p0 + sum(marginal_revenue(k, n, minv.get(k, 10000) or 10000) for k, n in st.items())
    P['P2 +库存@边际实现价'] = p2

    def pipe_val(pipe, off):
        v = 0.0
        for k, n in pipe.items():
            if k not in K.PRODUCTS or n <= 0: continue
            v += marginal_revenue(k, n, (minv.get(k, 10000) or 10000) + off.get(k, 0))
        return v

    my_pipe = pipeline(fs[seat]['tiles'], day)
    p3 = p2 + pipe_val(my_pipe, st)
    P['P3 +自己管线'] = p3
    op_pipe = pipeline(fs[1 - seat]['tiles'], day)
    P['P4 +自己−对手管线'] = p3 - pipe_val(op_pipe, st)
    # TV1 = 规划器【现役】终值代理(planner_agent._terminal_value 逐字等价):
    #   库存@挂牌价 + 动物剩余产出x2.0x挂牌x0.6 + 莓剩余次数x3.0x挂牌x0.6 + 其他作物 max(yu,3)x挂牌x0.6
    #   这才是 P4 真正要打败的对手, 不是 P0。
    _IV = {'GOOSE': (1, 'EGG'), 'COW': (2, 'MILK'), 'SHEEP': (3, 'WOOL')}
    tv = 0.0
    for k, n in st.items():
        tv += n * float(mpx.get(k, 0) or 0)
    for row in fs[seat]['tiles']:
        for t in (row if isinstance(row, list) else [row]):
            if not isinstance(t, dict): continue
            an = t.get('animal')
            if an in _IV:
                iv, prod = _IV[an]; rem = max(0, (29 - day) // iv)
                tv += rem * 2.0 * float(mpx.get(prod, 0) or 0) * 0.6 + (t.get('yield_units', 0) or 0) * float(mpx.get(prod, 0) or 0)
            elif t.get('kind') == 'PLANT':
                cr = t.get('crop'); age = day - (t.get('planted_day') or day); yu = t.get('yield_units', 0) or 0
                if cr == 'STRAWBERRY':
                    rem = sum(1 for a in (9, 11, 13, 15) if a > age)
                    tv += (yu + rem * 3.0) * float(mpx.get(cr, 0) or 0) * 0.6
                elif cr in mpx:
                    tv += max(yu, 3.0) * float(mpx.get(cr, 0) or 0) * 0.6
    P['TV1 现役代理'] = p0 + tv

    # P5: 只把【对手管线】减掉(不算自己的) —— 压制视角的最简形态
    P['P5 现金+库存−对手管线'] = p2 - pipe_val(op_pipe, st)
    return P


def _w(args):
    tp, seed, t0, ci = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(DEV + '/vN22c.py', 'a')
    ap = GA.load_agent(DEV + '/vN22c.py', 'p')
    for k, v in PERT[ci].items():
        assert k in ap._P, k
        ap._P[k] = v
    b = GA.load_agent(DEV + '/tape_agent.py', 'b')
    g = kagsim.Game(seed)
    mid = None
    for s in range(719):
        pol = ap if (t0 <= s < t0 + HZ) else a
        g.step(pol.agent(g.observe(0)), b.agent(g.observe(1)))
        if s + 1 == t0 + HZ:
            mid = g.observe(0)
    f = g.observe(0)['farms']
    return (tp, t0, ci, f[0]['money'] - f[1]['money'], dict(proxies(mid, 0)))


if __name__ == '__main__':
    from multiprocessing import Pool
    import time
    jobs = []
    for tp in TAPES:
        seed = int(json.load(open(tp))['seed'])
        for d in SNAP_D:
            for ci in range(KC):
                jobs.append((tp, seed, d * 24, ci))
    print('%d 录带 x %d 切点 = %d 个决策点, 每点 %d 候选 => %d 局'
          % (len(TAPES), len(SNAP_D), len(TAPES) * len(SNAP_D), KC, len(jobs)), flush=True)
    t0 = time.time()
    res = Pool(12).map(_w, jobs)
    print('  跑完 [%.0fs]' % (time.time() - t0), flush=True)
    G = collections.defaultdict(list)
    for tp, t, ci, fin, pv in res:
        G[(tp, t)].append((ci, fin, pv))
    rows = []
    for k in sorted(G):
        v = sorted(G[k])
        rows.append((k[0], k[1] // 24, [(x[1], x[2]) for x in v]))
    json.dump([[r[0], r[1], [[c[0], c[1]] for c in r[2]]] for r in rows],
              open('/mnt/d/kaggle/data/index/terminal_proxy5.json', 'w'))

    NAMES = list(rows[0][2][0][1].keys())

    def stats(rows_, nm):
        per = []
        best = 0
        sps = []
        for _, _, cands in rows_:
            o = [c[0] for c in cands]; p = [c[1][nm] for c in cands]
            n_ = d_ = 0
            for i, j in itertools.combinations(range(len(o)), 2):
                if o[i] == o[j]: continue
                d_ += 1
                if (o[i] - o[j]) * (p[i] - p[j]) > 0: n_ += 1
            if d_: per.append(n_ / float(d_))

            def rk(v):
                s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
                for a_, b_ in enumerate(s): r[b_] = a_
                return r
            ro, rp = rk(o), rk(p); n = len(o)
            sps.append(1 - 6.0 * sum((x - y) ** 2 for x, y in zip(ro, rp)) / (n * (n * n - 1)))
            if p.index(max(p)) == o.index(max(o)): best += 1
        m = sum(per) / len(per)
        sd = math.sqrt(sum((x - m) ** 2 for x in per) / max(1, len(per) - 1))
        return m, sd / math.sqrt(len(per)), sum(sps) / len(sps), best, per

    print()
    print('=' * 104)
    print('同状态跨候选排序验收 —— %d 决策点 x %d 候选(SE 按【决策点】聚类, 不按 pair)' % (len(rows), KC))
    print('=' * 104)
    print('%-24s %20s %12s %14s' % ('代理', '两两排序准确率±SE', 'Spearman', '选中真最优'))
    base = None
    out = {}
    for nm in NAMES:
        m, se, sp, best, per = stats(rows, nm)
        out[nm] = per
        if base is None: base = per
        print('%-24s %13.1f%% ± %-4.1f %12.3f %10d/%d' % (nm, 100 * m, 100 * se, sp, best, len(rows)))
    print('%-24s %13.1f%%%20s %10.1f/%d' % ('随机基线', 50.0, '0.000', len(rows) / float(KC), len(rows)))
    print()
    print('=' * 104)
    print('两两比较(配对到同一决策点, 这才是有效样本)')
    print('=' * 104)
    b = out[NAMES[0]]
    for nm in NAMES[1:]:
        d = [x - y for x, y in zip(out[nm], b)]
        m = sum(d) / len(d)
        sd = math.sqrt(sum((x - m) ** 2 for x in d) / max(1, len(d) - 1))
        se = sd / math.sqrt(len(d))
        print('  %-24s − P0 = %+6.1fpp ± %-4.1f  (%.2fσ)  %s'
              % (nm, 100 * m, 100 * se, abs(m) / se if se else 0,
                 '★ 显著优于 P0' if m > 0 and abs(m) / se > 2 else
                 ('⛔ 显著差于 P0' if m < 0 and abs(m) / se > 2 else '不显著')))
    print()
    print('按切点分层(代理只需要在早期准):')
    for d in SNAP_D:
        sub = [r for r in rows if r[1] == d]
        if not sub: continue
        line = '  d%-3d(%2d 点) ' % (d, len(sub))
        for nm in NAMES:
            m, se, sp, best, per = stats(sub, nm)
            line += ' %s %.0f%%' % (nm.split()[0], 100 * m)
        sp_ = [max(c[0] for c in r[2]) - min(c[0] for c in r[2]) for r in sub]
        print(line + '   | 神谕极差中位 %.0f' % sorted(sp_)[len(sp_) // 2])
