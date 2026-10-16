# -*- coding: utf-8 -*-
# RL 环境 R1(0923, USER「不做反应式, 做 RL」):市场层 MDP —— 单位动作仍由现役包产生(它只是「电机」), **市场单全部由策略决定**。
#   状态 s: 日/时 + 我方仓(9) + 种子(5) + 钱 + 市场库存(9) + 价格(9) + 我方农田(作物/畜/空格) + 对手可见农田 + 对手钱 + 剩余天数 + 本品今日已卖
#   动作 a: 每个可卖品的档位 {0, 1/4, 1/2, 全部} + 买麦/买肥档位 {0, 小, 大};一步一个决策点(每 4 步的店抽货后 + h21-23 仓清理窗)
#   奖励 r: 终局钱差(胜负);训练 = 分支采样(同一局同一决策点分叉 K 个动作各打到终局)⇒ 组内优势 A(s,a) ⇒ 拟合 Q ⇒ argmax 即新策略
#   ⛔ 不改单位动作(嫁接定律:改带内部校准会崩);市场单是纯覆盖层, 已验证安全(busyaprime 的 V54 fork 即此类)。
#   用法(采样): BODY=<包> OPP=v56 N=120 K=4 NPROC=12 python rl/market_env.py
import os, sys, json, glob, random, itertools, importlib.util, multiprocessing as mp, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
DEV = '/home/mio/kaggriculture/dev'; AN = '/mnt/d/kaggle/data/analysis'; OUT = AN + '/rl/market_mdp'
BODY = os.environ.get('BODY', DEV + '/sub_vT7h17_tet.py'); OPPS = [o for o in os.environ.get('OPP', 'v56,v54').split(',') if o]
OPPF = {'v56': DEV + '/ext_ahmed56.py', 'v54': DEV + '/ext_ahmed54.py', 'v13': DEV + '/ext_thomas_v13.py', 'v53': DEV + '/ext_ahmed53.py'}
N = int(os.environ.get('N', '120')); K = int(os.environ.get('K', '4')); NPROC = int(os.environ.get('NPROC', '12')); SEED0 = int(os.environ.get('SEED0', '3200001'))
BUDGET = float(os.environ.get('BUDGET', '1.0'))    # 采样时把再选预算压到 1 s(带层决策冻结, 只学市场)
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
FRACS = [0.0, 0.25, 0.5, 1.0]
os.makedirs(OUT, exist_ok=True)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def feats(obs, me, sold_today):
    fm = obs['farms'][me]; fo = obs['farms'][1 - me]; pv = obs.get('private') or {}; shed = pv.get('shed') or {}; seeds = pv.get('seeds') or {}
    mk = obs.get('market') or {}; mi = mk.get('inventory') or {}; px = mk.get('prices') or {}
    f = {'day': obs.get('day', 0), 'hour': obs.get('hour', 0), 'left': 29 - obs.get('day', 0), 'money': float(fm.get('money') or 0), 'opp_money': float(fo.get('money') or 0)}
    for it in ITEMS:
        f['shed_' + it] = float(shed.get(it, 0) or 0); f['mi_' + it] = float(mi.get(it, 0) or 0); f['px_' + it] = float(px.get(it, 0) or 0); f['sold_' + it] = float(sold_today.get(it, 0))
    for cr in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON'): f['seed_' + cr] = float(seeds.get(cr, 0) or 0)
    def grid(farm, pre):
        c = {}
        for row in farm.get('tiles') or []:
            for t in row:
                if isinstance(t, dict):
                    k = t.get('kind')
                    if k == 'ANIMAL': c['a_' + str(t.get('animal'))] = c.get('a_' + str(t.get('animal')), 0) + 1
                    elif k == 'PLANT':
                        c['c_' + str(t.get('crop'))] = c.get('c_' + str(t.get('crop')), 0) + 1
                        if (t.get('yield_units') or 0) > 0: c['ripe'] = c.get('ripe', 0) + 1
                    elif k == 'EMPTY': c['empty'] = c.get('empty', 0) + 1
        for kk in ('a_COW', 'a_SHEEP', 'a_CHICKEN', 'c_WHEAT', 'c_CARROT', 'c_TOMATO', 'c_STRAWBERRY', 'c_MELON', 'ripe', 'empty'): f[pre + kk] = c.get(kk, 0)
    grid(fm, 'my_'); grid(fo, 'op_')
    f['n_hands'] = len(fm.get('hands') or []); f['shops'] = len(((obs.get('town') or {}).get('unlocked_shops')) or [])
    return f


def apply_action(base_mkt, obs, me, act):
    """act = {item: frac_idx} + {'buy_wheat': i, 'buy_fert': i};返回新的 market 单(≤10)"""
    pv = obs.get('private') or {}; shed = pv.get('shed') or {}
    out = []
    for it, fi in act.get('sell', {}).items():
        q = int(float(shed.get(it, 0) or 0) * FRACS[fi])
        if q > 0: out.append(['SELL', it, q])
    for kind, it in (('buy_wheat', 'WHEAT'), ('buy_fert', 'FERTILIZER')):
        i = act.get(kind, 0)
        if i: out.append(['BUY_PRODUCT', it, [0, 10, 30][i]])
    if act.get('partial'):                                                    # 扰动模式: 只替换被点名品的 SELL, 其余单原样保留
        touched = set(act.get('sell', {}))
        keep = [o for o in base_mkt if not (o and o[0] == 'SELL' and o[1] in touched)]
        return (keep + out)[:10]
    keep = [o for o in base_mkt if o and o[0] not in ('SELL',) and not (o[0] == 'BUY_PRODUCT' and o[1] in ('WHEAT', 'FERTILIZER'))]   # 保留买种/买畜/买地/雇工
    return (keep + out)[:10]


def play(seed, shops, opp_name, me, policy=None, force=None):
    """policy(f, obs, me) -> act;force = {step: act} 在该步强制某动作。返回 (margin, won, log)"""
    import kagsim
    A = load(BODY, 'body'); B = load(OPPF[opp_name], 'opp')
    try: A._state.clear()
    except Exception: pass
    try: A.J1C_BUDGET = BUDGET
    except Exception: pass
    opp_fn = B.agent
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); log = []; sold = {}
    for t in range(719):
        o_me = g.observe(me); o_me['step'] = t; o_op = g.observe(1 - me); o_op['step'] = t
        try: a = A.agent(o_me, None)
        except Exception: a = {'farmer': ['PASS'], 'hands': [], 'market': []}
        if t % 24 == 0: sold = {}
        dec = (t % 4 == 1) or (o_me.get('hour', 0) in (21, 22, 23))          # 决策点: 店抽货后 + 夜间清仓窗
        if dec and (policy or force):
            f = feats(o_me, me, sold)
            act = (force or {}).get(t) or (policy(f, o_me, me) if policy else None)
            if act is not None:
                a = dict(a); a['market'] = apply_action(a.get('market') or [], o_me, me, act)
                log.append({'step': t, 'f': f, 'act': act})
        for o in (a.get('market') or []):
            if o and o[0] == 'SELL' and len(o) > 2: sold[o[1]] = sold.get(o[1], 0) + int(o[2])
        try: b = opp_fn(o_op, None)
        except Exception: b = {'farmer': ['PASS'], 'hands': [], 'market': []}
        acts = {me: a, 1 - me: b}; g.step(acts[0], acts[1])
    fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    return fm[me]['money'] - fm[1 - me]['money'], int(fm[me]['money'] > fm[1 - me]['money']), log


def baseline_policy(f, obs, me):
    return None      # 不覆盖 = 用包自带的市场层(基线)


def perturb_policy(rng, p_touch=0.06, n_items=1):
    """以现役市场层为中心的扰动: 绝大多数决策点不动(返回 None = 用包自带的单);
       偶尔(概率 p_touch)只改 1-2 个品的卖出档位 —— 这样样本落在基线附近, 学得到梯度, 不会全是灾难局。"""
    def p(f, obs, me):
        if rng.random() > p_touch: return None
        pv = obs.get('private') or {}; shed = pv.get('shed') or {}
        have = [it for it in ITEMS if float(shed.get(it, 0) or 0) > 0]
        if not have: return None
        pick = rng.sample(have, min(n_items, len(have)))
        return {'sell': {it: rng.randrange(1, len(FRACS)) for it in pick}, 'buy_wheat': 0, 'buy_fert': 0, 'partial': True}
    return p


def log_policy(store):
    def p(f, obs, me):
        pv = obs.get('private') or {}; shed = pv.get('shed') or {}
        have = [it for it in ITEMS if float(shed.get(it, 0) or 0) >= 3]
        if have: store.append({'step': obs['step'], 'f': f, 'have': have})
        return None                                    # 只记录, 不覆盖(基线 = 包自带市场层)
    return p


def job(args):
    """一步反事实: 基线整局(记录所有决策点) → 随机挑 K 个决策点, 每个只改 1 个品的卖出档位, 各重打整局。
       优势 A(s,a) = margin(改) − margin(基线)(同种子/店序/对手, 共同随机数)。"""
    idx, seed, shops, opp, me = args; f = '%s/%04d_%s_s%d.json' % (OUT, idx, opp, me)
    if os.path.exists(f): return f
    t0 = time.time(); store = []
    mg0, w0, _ = play(seed, shops, opp, me, policy=log_policy(store))
    rng = random.Random(seed); branches = []
    pts = rng.sample(store, min(K, len(store))) if store else []
    for k, pt in enumerate(pts):
        it = rng.choice(pt['have']); fi = rng.randrange(1, len(FRACS))
        act = {'sell': {it: fi}, 'buy_wheat': 0, 'buy_fert': 0, 'partial': True}
        mg, w, _ = play(seed, shops, opp, me, force={pt['step']: act})
        branches.append({'k': k, 'step': pt['step'], 'item': it, 'frac': fi, 'f': pt['f'], 'margin': mg, 'won': w, 'adv': mg - mg0})
    json.dump({'seed': seed, 'shops': shops, 'opp': opp, 'seat': me, 'base_margin': mg0, 'base_won': w0, 'n_dec': len(store), 'branches': branches, 'secs': round(time.time() - t0, 1)}, open(f, 'w'))
    return f


if __name__ == '__main__':
    rng = random.Random(923); jobs = []
    for i in range(N):
        a, b = rng.choice(SHOPS), rng.choice(SHOPS); sh = [a, b] + [rng.choice(SHOPS) for _ in range(6)]
        jobs.append((i, SEED0 + i, sh, OPPS[i % len(OPPS)], i % 2))
    jobs = [j for j in jobs if not os.path.exists('%s/%04d_%s_s%d.json' % (OUT, j[0], j[3], j[4]))]
    print('市场层 RL 采样: %d 局上下文 × (1 基线 + %d 扰动轨迹), 预算 %.1fs' % (len(jobs), K, BUDGET), flush=True); t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=4) as pool:
        for i, _ in enumerate(pool.imap_unordered(job, jobs, chunksize=1)):
            if (i + 1) % 10 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(jobs), time.time() - t0), flush=True)
    fs = glob.glob(OUT + '/*.json'); rec = [json.load(open(f)) for f in fs]
    if rec:
        br = [b for r in rec for b in r['branches']]
        bw = sum(r['base_won'] for r in rec) / len(rec); bm = sum(r['base_margin'] for r in rec) / len(rec)
        pos = sum(1 for b in br if b['adv'] > 0); zero = sum(1 for b in br if b['adv'] == 0)
        import statistics as st
        print('基线 %d 局: 胜率 %.1f%% 均差 %+.0f;决策点中位 %d/局' % (len(rec), 100 * bw, bm, st.median([r['n_dec'] for r in rec])))
        print('一步反事实 %d 条: 优势 >0 %d (%.0f%%) / =0 %d / <0 %d | 优势中位 %+.0f 均 %+.0f | 最大 %+.0f' % (
            len(br), pos, 100 * pos / max(1, len(br)), zero, len(br) - pos - zero, st.median([b['adv'] for b in br]), sum(b['adv'] for b in br) / max(1, len(br)), max(b['adv'] for b in br)))
