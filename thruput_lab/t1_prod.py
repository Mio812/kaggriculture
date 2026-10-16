# T1: 产量来源分解 + 单位-小时会计. 只读: 不改任何 agent.
# 一次 episode 同时收集 (a) tile 状态机事件 -> 播种/收获/死亡/建造/放置/逃跑/tile-hours
#                       (b) 单位-小时分类 ACT/MOVE/PASS (定义抄 executor_lab/p1_walk.py)
#                       (c) telemetry produced_by_item / sold_by_item / refused_*
# 对手 = 恒 PASS. 用法: python t1_prod.py <标签> <agent文件> <seed> [seed...]
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
OUT = '/mnt/d/kaggle/kaggriculture/thruput_lab/out'
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
ONESHOT = {'WHEAT', 'CARROT', 'MELON'}
ANIMALS = ('GOOSE', 'COW', 'SHEEP')
PROD_OF = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}
PASSACT = {'farmer': ['PASS'], 'hands': [], 'market': []}


def tkey(t):
    """把 tile 压成可比较的轻量元组."""
    if t is None: return ('FREE',)
    if t == 'LOCKED': return ('LOCKED',)
    k = t.get('kind')
    if k == 'PLANT':
        return ('PLANT', t.get('crop'), t.get('planted_day'), t.get('yield_units', 0))
    if k == 'WEED': return ('WEED',)
    a = t.get('animal')
    if a: return ('ANIMAL', a, t.get('placed_day'), t.get('yield_units', 0))
    return ('PEN', k)   # 空 COOP / PASTURE


KNOBS = json.loads(os.environ.get('KNOBS', '{}'))


def run(label, fname, seed):
    a = GA.load_agent(os.path.join(DEV, fname), 'c')
    if KNOBS: a._P.update(KNOBS)
    g = kagsim.Game(seed)

    ev = collections.Counter()                 # 事件计数
    plant_by_crop = collections.Counter()       # 观测到的实际播种(FREE->PLANT)
    plant_by_crop_day = collections.defaultdict(collections.Counter)
    death_by_crop = collections.Counter()       # PLANT->WEED (缺水/衰减归零)
    harv_ev = collections.Counter()             # 收获事件数(不是单位数)
    harv_units = collections.Counter()          # 从 tile 差分推的收获单位数
    lifespan = collections.defaultdict(list)    # crop -> [占地小时数]
    born = {}                                   # (x,y) -> (crop, step)
    tileh = collections.Counter()               # tile 状态 -> 小时数(只数非 LOCKED)
    unlocked_h = 0
    idle_h_seeds = 0                            # 空 tile-hour 且手上有该作物种子

    unit_h = collections.Counter()
    trips = collections.defaultdict(list)
    pending = {}
    emitted = collections.Counter()             # 发出的动作(含非法)
    mkt_orders = collections.Counter()          # 市场单类型
    mkt_len = []                                # 每小时市场单数
    hands_noon = {}
    animals_day = collections.defaultdict(collections.Counter)   # day -> {kind: n}
    fed_cov = collections.Counter()             # 'fed'/'cared'/'tot' 在 h23 观测
    animal_days = collections.Counter()
    seeds_day = {}
    money_day = {}
    shed_day = {}
    tel_day = {}

    prev = None
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]; priv = o['private']
        tiles = me['tiles']
        pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
        seeds = priv['seeds']

        # ---- tile 差分 ----
        cur = {}
        nfree = 0
        for y in range(10):
            for x in range(10):
                k = tkey(tiles[y][x]); cur[(x, y)] = k
                if k[0] == 'LOCKED': continue
                tileh[k[0]] += 1
                if k[0] == 'FREE': nfree += 1
        unlocked_h += sum(1 for k in cur.values() if k[0] != 'LOCKED')
        if nfree and sum(seeds.values()) > 0:
            idle_h_seeds += nfree
        if prev is not None:
            for c, k in cur.items():
                p = prev.get(c)
                if p == k: continue
                if p is not None and p[0] == 'FREE' and k[0] == 'PLANT':
                    plant_by_crop[k[1]] += 1; plant_by_crop_day[d][k[1]] += 1
                    born[c] = (k[1], t)
                elif p is not None and p[0] == 'PLANT' and k[0] == 'WEED':
                    death_by_crop[p[1]] += 1
                    if c in born: lifespan[p[1]].append(t - born.pop(c)[1])
                elif p is not None and p[0] == 'PLANT' and k[0] == 'FREE':
                    # 一次性作物被收 (yu>0) 或被 DIG (yu 任意)
                    if p[1] in ONESHOT and p[3] > 0:
                        harv_ev[p[1]] += 1; harv_units[p[1]] += p[3]
                    else:
                        ev['DIG_LIVE_PLANT'] += 1
                    if c in born: lifespan[p[1]].append(t - born.pop(c)[1])
                elif p is not None and p[0] == 'PLANT' and k[0] == 'PLANT' and k[3] < p[3]:
                    harv_ev[p[1]] += 1; harv_units[p[1]] += (p[3] - k[3])
                elif p is not None and p[0] == 'FREE' and k[0] == 'PEN':
                    ev['BUILD_' + k[1]] += 1
                elif p is not None and p[0] == 'PEN' and k[0] == 'ANIMAL':
                    ev['PLACE_' + k[1]] += 1
                elif p is not None and p[0] == 'ANIMAL' and k[0] == 'PEN':
                    ev['FLEE_' + p[1]] += 1
                elif p is not None and p[0] == 'ANIMAL' and k[0] == 'ANIMAL' and k[3] < p[3]:
                    harv_ev[PROD_OF[k[1]]] += 1; harv_units[PROD_OF[k[1]]] += (p[3] - k[3])
                elif p is not None and p[0] == 'WEED' and k[0] == 'FREE':
                    ev['DIG_WEED'] += 1
        prev = cur

        # ---- 每日快照 ----
        if h == 12:
            hands_noon[d] = len(me['hands'])
            cnt = collections.Counter()
            for y in range(10):
                for x in range(10):
                    tl = tiles[y][x]
                    if isinstance(tl, dict) and tl.get('animal'): cnt[tl['animal']] += 1
            animals_day[d] = cnt
            for kk, vv in cnt.items(): animal_days[kk] += vv
            seeds_day[d] = dict(seeds); money_day[d] = me['money']
            shed_day[d] = {kk: vv for kk, vv in priv['shed'].items() if vv}
            tel_day[d] = dict(g.telemetry(0)['produced_by_item'])
        if h == 23:
            for y in range(10):
                for x in range(10):
                    tl = tiles[y][x]
                    if isinstance(tl, dict) and tl.get('animal'):
                        fed_cov['tot'] += 1
                        fed_cov['fed'] += 1 if tl.get('fed_today') else 0
                        fed_cov['cared'] += 1 if tl.get('cared_today') else 0

        # ---- agent 决策 ----
        act = a.agent(o)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        for m in (act.get('market') or []):
            mkt_orders[m[0] if isinstance(m, (list, tuple)) and m else str(m)] += 1
        mkt_len.append(len(act.get('market') or []))
        for ui, u in enumerate(ops):
            if not u:
                unit_h['PASS'] += 1; pending.pop(ui, None); continue
            k = u[0]
            emitted[k if k != 'PLANT' else 'PLANT:' + str(u[1])] += 1
            if k in MOVES:
                pending[ui] = pending.get(ui, 0) + 1
            elif k == 'PASS':
                n = pending.pop(ui, 0); unit_h['PASS'] += 1
                if n: unit_h['MOVE:ABORTED'] += n; trips['ABORTED'].append(n)
            else:
                n = pending.pop(ui, 0); unit_h['ACT:' + k] += 1
                if n: unit_h['MOVE:' + k] += n; trips[k].append(n)
                else: trips[k].append(0)
        if h == 23: pending = {}
        g.step(act, PASSACT)

    tl = g.telemetry(0)
    for ui, n in pending.items(): unit_h['MOVE:UNRESOLVED'] += n
    return {
        'label': label, 'seed': seed, 'money': g.observe(0)['farms'][0]['money'],
        'tel': {k: (dict(v) if hasattr(v, 'keys') else v) for k, v in tl.items()},
        'plant_by_crop': dict(plant_by_crop), 'death_by_crop': dict(death_by_crop),
        'plant_by_day': {str(d): dict(c) for d, c in plant_by_crop_day.items()},
        'harv_ev': dict(harv_ev), 'harv_units': dict(harv_units), 'ev': dict(ev),
        'lifespan': {k: [len(v), sum(v) / max(1, len(v))] for k, v in lifespan.items()},
        'tileh': dict(tileh), 'unlocked_h': unlocked_h, 'idle_h_seeds': idle_h_seeds,
        'unit_h': dict(unit_h), 'emitted': dict(emitted),
        'trips': {k: [len(v), sum(v) / max(1, len(v))] for k, v in trips.items()},
        'mkt_orders': dict(mkt_orders), 'mkt_len_mean': sum(mkt_len) / len(mkt_len),
        'mkt_len_10': sum(1 for x in mkt_len if x >= 10),
        'hands_noon': {str(k): v for k, v in hands_noon.items()},
        'animals_day': {str(d): dict(c) for d, c in animals_day.items()},
        'animal_days': dict(animal_days), 'fed_cov': dict(fed_cov),
        'seeds_day': {str(k): v for k, v in seeds_day.items()},
        'money_day': {str(k): v for k, v in money_day.items()},
        'shed_day': {str(k): v for k, v in shed_day.items()},
        'tel_day': {str(k): v for k, v in tel_day.items()},
    }


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    label, fname = sys.argv[1], sys.argv[2]
    seeds = [int(s) for s in sys.argv[3:]]
    for s in seeds:
        r = run(label, fname, s)
        json.dump(r, open(os.path.join(OUT, '%s_%d.json' % (label, s)), 'w'))
        p = r['tel']['produced_by_item']; sd = r['tel']['sold_by_item']
        print('%-8s seed %d  produced %d (ex-fert %d)  sold %d  money %.0f' % (
            label, s, sum(p.values()), sum(p.values()) - p.get('FERTILIZER', 0),
            sum(sd.values()), r['money']), flush=True)
