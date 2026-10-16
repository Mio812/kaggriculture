# -*- coding: utf-8 -*-
# 0925 刀锋局解剖: 用带计数器的引擎副本(engine/kagsim_tel, 已与原引擎逐日对拍一致)重打闸门里的同一批活打对局
#   (网格与 record_live_pool.py 完全相同: GRID_SEED / SEED0 / K / 席位规则), 逐日记录双方 钱 + 累计遥测(逐品类收入、分类支出、
#   单位动作生效/无效次数、仓溢出、卖单死单), 终局记录没卖掉的仓存与背包, 以及双方逐步动作(供之后做同步卖单/槽位分析)。
#   先核对: 终局双方钱必须与闸门记录逐美元相同(确定性), 否则该局标 mismatch。
#   用法: OPP=/home/mio/kaggriculture/dev/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py OUT=/mnt/d/kaggle/data/analysis/knife_v57_h20 \
#         REF=/mnt/d/kaggle/data/analysis/gate_v57_g924_h20 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 python intent/knife_anatomy.py /home/mio/kaggriculture/dev/sub_vT7h20_tet.py
import os, sys, json, time, random, importlib.util, itertools, multiprocessing as mp
TEL = os.environ.get('KAGSIM_TEL', '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel')   # 0926: kagsim_tel2 = 加畜计数器(出逃/封顶/照料加成丢失/肥未收)
sys.path.insert(0, TEL)
OUR = sys.argv[1]; OPP = os.environ['OPP']; OUT = os.environ['OUT']; REF = os.environ.get('REF', '')
K = int(os.environ.get('K', '2')); NPROC = int(os.environ.get('NPROC', '8'))
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
NAME = os.environ.get('NAME', 'knife')
PRODUCTS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def tel_of(g, s):
    t = g.telemetry(s)
    return {k: (dict(v) if hasattr(v, 'items') else v) for k, v in t.items()}


def game(args):
    import kagsim
    idx, pre, k, seed, shops, opp_seat = args
    fn = os.path.join(OUT, 'knife_%03d_s%d.json' % (idx, opp_seat))
    if os.path.exists(fn):
        return fn
    me = 1 - opp_seat
    A = load(OUR, 'ours'); B = load(OPP, 'opp'); mods = {me: A, opp_seat: B}
    for m in mods.values():
        try: m._state.clear()
        except Exception: pass
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    acts_log = {0: [], 1: []}; money = {0: [], 1: []}; daily = []; t0 = time.time(); errs = {0: 0, 1: 0}
    for t in range(719):
        acts = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t
            try: acts[s] = mods[s].agent(o, None)
            except Exception:
                errs[s] += 1; acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
            acts_log[s].append(acts[s])
        g.step(acts[0], acts[1])
        f = g.observe(0)['farms']
        money[0].append(f[0]['money']); money[1].append(f[1]['money'])
        if t % 24 == 23 or t == 718:
            daily.append({'t': t, 'money': [f[0]['money'], f[1]['money']], 'tel': [tel_of(g, 0), tel_of(g, 1)]})
    end = {}
    for s in (0, 1):
        o = g.observe(s); px = o['market'].get('prices', {}) if isinstance(o.get('market'), dict) else {}
        shed = {k: v for k, v in o['private']['shed'].items() if v}
        bag = {}
        for inv in o['private']['inventories']:
            for k2, v in inv.items(): bag[k2] = bag.get(k2, 0) + v
        end[s] = {'shed': shed, 'bag': bag, 'prices': px}
    kagsim.set_shop_schedule([])
    fm = g.observe(0)['farms']
    rec = {'idx': idx, 'seed': seed, 'shops': shops, 'me': me, 'opp_seat': opp_seat, 'pre': pre, 'k': k,
           'money_final': [fm[0]['money'], fm[1]['money']], 'margin_me': fm[me]['money'] - fm[opp_seat]['money'],
           'daily': daily, 'money_steps': money, 'end': end, 'errors': errs, 'secs': round(time.time() - t0, 1),
           'acts': acts_log}
    reps = []
    try:
        for x in ((getattr(A, '_J1', None) or {}).get('repicks') or []):
            reps.append({k2: x.get(k2) for k2 in ('step', 'from', 'to', 'book', 'prior', 'evaluated', 'model')})
    except Exception: pass
    rec['our_repicks'] = reps
    if REF:   # 确定性核对: 闸门记录(对手视角 bank/opp_bank)
        rf = os.path.join(REF, 'live_%s_%03d_s%d.json' % (os.path.basename(REF.rstrip('/')), idx, opp_seat))
        try:
            r = json.load(open(rf)); rec['ref'] = [r['bank'], r['opp_bank']]
            rec['match'] = (abs(r['bank'] - fm[opp_seat]['money']) < 0.5 and abs(r['opp_bank'] - fm[me]['money']) < 0.5)
        except Exception as e:
            rec['ref_err'] = str(e)[:80]
    json.dump(rec, open(fn + '.tmp', 'w')); os.replace(fn + '.tmp', fn)
    return fn


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); rng = random.Random(int(os.environ.get('GRID_SEED', '915'))); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(K):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '3000001')) + idx
            jobs.append((idx, a[:5] + '|' + b[:5], k, seed, shops, idx % 2)); idx += 1
    ONLY = os.environ.get('ONLY')   # 逗号分隔的 idx 子集
    if ONLY:
        keep = {int(x) for x in ONLY.split(',')}; jobs = [j for j in jobs if j[0] in keep]
    LIMIT = int(os.environ.get('LIMIT', '0'))
    if LIMIT: jobs = jobs[:LIMIT]
    t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=int(os.environ.get('MAXTASKS', '4'))) as pool:
        res = pool.map(game, jobs, chunksize=1)
    print('完成 %d 局 → %s [%.0fs]' % (len(res), OUT, time.time() - t0), flush=True)
