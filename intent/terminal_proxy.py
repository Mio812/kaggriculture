# -*- coding: utf-8 -*-
# 终值代理:神谕 + 五档代理 + 【同状态跨候选】排序验收。
#
# 为什么必须做(RUNS L982):截断 rollout 在 t+H 只看钱、无终值代理 => 规划器在视野边界系统性【清算】
#   (卖牲畜/不种地/不投资, 回报落在视野外) => 量到的是「视野长度 × 缺终值」, 偏差方向确定。
#   L982 原文:「真结论待『截断 + 终值代理』重测;两种读法对预算架构含义相反」。
#
# 验收口径(memory/within-state-ranking-rule, 已踩过两次):
#   给搜索用的模型必须按【同状态跨候选】的序验收, 不是 MAE。
#   学习 V 曾离线 MAE 好 3.3x 却在环里 -2.5 sigma。
#
# 协议:
#   1 真局跑到 t, 取全观测快照
#   2 从快照出发, 用 K 个扰动策略各走 H 步 => K 个不同的 t+H 状态(候选)
#   3 每个候选用【同一个基线策略】跑到 719 步 => 神谕真终值(钱差)
#   4 在 t+H 状态上算五档代理
#   5 比 Spearman 与两两排序准确率(这才是搜索真正用到的量)
import os, sys, json, glob, math, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
import importlib.util as ilu
for p in ('/mnt/d/kaggle/kaggriculture/kaggriculture.py', '/home/mio/kaggriculture/kaggriculture.py'):
    if os.path.exists(p):
        _sp = ilu.spec_from_file_location('K', p)
        break
K = ilu.module_from_spec(_sp); _sp.loader.exec_module(K)
CROPS, ANIMALS = K.CROPS, K.ANIMALS
FAT = 1


def mprice(item, inv):
    return float(K.market_price(item, int(inv)))


def marginal_revenue(item, n, inv0):
    """卖 n 件的总收入: 逐件沿曲线, $1 地板成交不加库存(引擎 L657-660)。"""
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
    """棋盘上还没兑现的产出(件)。只用可见信息 => 对手也能算。"""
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
    """五档终值代理, 全部是「钱差」口径。"""
    fs = obs['farms']
    me = fs[seat]['money']; op = fs[1 - seat]['money']
    minv = (obs.get('market') or {}).get('inventory') or {}
    mpx = (obs.get('market') or {}).get('prices') or {}
    day = obs.get('day', 0)
    P = collections.OrderedDict()
    p0 = me - op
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
    return P


TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:4]
SNAP_T = [12 * 24, 18 * 24, 22 * 24]
HZ = 48
PERT = [{}, {'straw_cap': 20}, {'melon_cap': 8}, {'cap_sheep': 6},
        {'wheat_cap': 40}, {'harv_full_k': 1.0}, {'cap_cow': 6}, {'hands_late': 8}]
KC = len(PERT)


def fresh(tp, path, knobs=None):
    os.environ['TAPE_FILE'] = tp
    m = GA.load_agent(path, 'x')
    for k, v in (knobs or {}).items():
        assert k in m._P, k
        m._P[k] = v
    return m


# 不用 set_state: 它的第 4 个参数是【对手私有状态的填充】(planner 用 1000 件仓库的假仓),
# 拿它做神谕会让录带对手凭空多出货 => 终值被污染。
# 改成同一局从头跑, 只在 [t0, t0+HZ) 这一段换扰动策略 —— 等价且精确, kagsim 够快(~0.15 s/局)。
def play(tp, seed, t0, knobs, want_mid_at=None):
    a = fresh(tp, DEV + '/vN22c.py'); ap = fresh(tp, DEV + '/vN22c.py', knobs)
    b = fresh(tp, DEV + '/tape_agent.py')
    g = kagsim.Game(seed)
    mid = None
    for s in range(719):
        pol = ap if (t0 <= s < t0 + HZ) else a
        g.step(pol.agent(g.observe(0)), b.agent(g.observe(1)))
        if want_mid_at is not None and s + 1 == want_mid_at:
            mid = g.observe(0)
    f = g.observe(0)['farms']
    return f[0]['money'] - f[1]['money'], mid


rows = []
for tp in TAPES:
    seed = int(json.load(open(tp))['seed'])
    for t0 in SNAP_T:
        cands = []
        for ci in range(KC):
            fin, mid = play(tp, seed, t0, PERT[ci], want_mid_at=t0 + HZ)
            cands.append((fin, proxies(mid, 0)))
        spread = max(c[0] for c in cands) - min(c[0] for c in cands)
        rows.append((os.path.basename(tp), t0 // 24, cands, spread))
        print('  快照 %-16s d%-3d 神谕跨候选极差 %8.0f' % (os.path.basename(tp)[:16], t0 // 24, spread), flush=True)

json.dump([[r[0], r[1], [[c[0], dict(c[1])] for c in r[2]], r[3]] for r in rows],
          open('/mnt/d/kaggle/data/index/terminal_proxy.json', 'w'))

NAMES = list(rows[0][2][0][1].keys())
print()
print('=' * 96)
print('同状态跨候选排序验收(%d 个决策点 x %d 候选)' % (len(rows), KC))
print('=' * 96)
print('%-24s %14s %14s %14s' % ('代理', '两两排序准确率', 'Spearman 均值', '选中真最优'))
for nm in NAMES:
    acc_n = acc_d = 0; sps = []; best = 0
    for _, _, cands, _sp in rows:
        o = [c[0] for c in cands]; p = [c[1][nm] for c in cands]
        for i, j in itertools.combinations(range(len(o)), 2):
            if o[i] == o[j]: continue
            acc_d += 1
            if (o[i] - o[j]) * (p[i] - p[j]) > 0: acc_n += 1

        def rk(v):
            s = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
            for a_, b_ in enumerate(s): r[b_] = a_
            return r
        ro, rp = rk(o), rk(p); n = len(o)
        sps.append(1 - 6.0 * sum((x - y) ** 2 for x, y in zip(ro, rp)) / (n * (n * n - 1)))
        if p.index(max(p)) == o.index(max(o)): best += 1
    print('%-24s %13.1f%% %14.3f %10d/%d' % (nm, 100.0 * acc_n / max(1, acc_d),
                                             sum(sps) / len(sps), best, len(rows)))
print()
print('  随机基线: 两两 50.0%%  Spearman 0.000  选中真最优 %.1f/%d' % (len(rows) / float(KC), len(rows)))
