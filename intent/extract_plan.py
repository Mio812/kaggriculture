# 意图层第一步(知识,不是构造): 从 52 个 2,728-3,021 分席位的真回放里抽出【计划轨迹】。
#
# 为什么先做这个: CONDITIONAL_PLAN.md 推导出「计划必须条件化在供给流 φ 上」, 但那是纸面推导,
#   从没用顶尖玩家的真实数据检验过。今天拿到 52 个顶尖席位的完整回放, 可以直接问三个问题:
#     Q1 顶尖之间的计划方差有多大? (方差小 => 存在一个可学的规范计划; 方差大 => 计划必然是条件化的)
#     Q2 我们的缺口在哪一天、哪个品类打开?
#     Q3 他们的计划真的随 φ 变吗? (检验条件化假设本身)
#
# 每日宏观向量(day 0..29, 取每天 h0 的快照 + 当天累计流量):
#   存量: 5 作物在场格数 / 3 畜群数 / 雇工数 / 已解锁象限 / 现金 / 仓内逐品类
#   流量: 当天各品类卖出件数与均价 / 买麦买肥件数 / 新种植数 / 收获数
#   φ:   市场逐品类库存(相对 I0)/ 对手农场构成 / 已开店数
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import teacher_run as TR

ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
ANIM = ('COW', 'SHEEP', 'GOOSE')
OUT = '/mnt/d/kaggle/data/intent'


def farm_snapshot(f, day):
    """在场存量: 作物格数 / 畜群 / 雇工 / 象限 / 现金。"""
    c = collections.Counter()
    a = collections.Counter()
    free = weeds = 0
    for row in f['tiles']:
        for t in row:
            if t is None:
                free += 1
            elif isinstance(t, dict):
                k = t.get('kind')
                if k == 'PLANT':
                    c[t.get('crop')] += 1
                elif k == 'WEED':
                    weeds += 1
                elif k in ('PASTURE', 'COOP') and t.get('animal'):
                    a[t['animal']] += 1
    return ([float(c[x]) for x in CROPS] + [float(a[x]) for x in ANIM]
            + [float(len(f.get('hands') or [])), float(len(f.get('unlocked_quadrants') or ['NW'])),
               float(f['money']), float(free), float(weeds)])


def one(args):
    eid, seat, score = args
    d = json.load(open(TR.GOLD + '/%d.json' % eid))
    steps = d['steps']
    rows = []
    sold = collections.Counter()
    rev = collections.Counter()
    bought = collections.Counter()
    planted = harv = 0
    bad = [0]
    cur_day = -1
    snap = None
    phi = None
    for t in range(len(steps)):
        cell = steps[t][seat] if len(steps[t]) > seat else None
        o = (cell or {}).get('observation') or None
        act = (cell or {}).get('action') or None
        if o is None or 'farms' not in o:
            continue
        o.setdefault('player', seat)
        day = o['day']
        if day != cur_day:
            if snap is not None:
                rows.append([eid, seat, score, cur_day] + snap + phi
                            + [float(sold[i]) for i in ITEMS]
                            + [float(rev[i] / sold[i]) if sold[i] else 0.0 for i in ITEMS]
                            + [float(bought['WHEAT']), float(bought['FERTILIZER']),
                               float(planted), float(harv)])
            sold = collections.Counter(); rev = collections.Counter()
            bought = collections.Counter(); planted = harv = 0
            cur_day = day
            me, op = o['farms'][seat], o['farms'][1 - seat]
            snap = farm_snapshot(me, day)
            inv = o['market']['inventory']
            phi = ([float(inv.get(i, 10000) - 10000) for i in ITEMS]        # 相对 I0 的位置
                   + [float(o['market']['prices'].get(i, 0)) for i in ITEMS]
                   + farm_snapshot(op, day)[:8]                              # 对手作物+畜群构成
                   + [float(len((o.get('town') or {}).get('unlocked_shops') or []))])
        if act:
            for mo in (act.get('market') or []):
                # 防御性解析: 少数局里有异形条目(数量位不是 int), 跳过并计数, 不让整局崩
                if not mo or len(mo) < 3 or not isinstance(mo[1], str):
                    continue
                try:
                    q = int(mo[2])
                except (TypeError, ValueError):
                    bad[0] += 1
                    continue
                if mo[0] == 'SELL':
                    sold[mo[1]] += q
                    rev[mo[1]] += q * float(o['market']['prices'].get(mo[1], 0) or 0)
                elif mo[0] == 'BUY_PRODUCT':
                    bought[mo[1]] += q
            for op_ in [act.get('farmer')] + list(act.get('hands') or []):
                if not op_:
                    continue
                if op_[0] == 'PLANT':
                    planted += 1
                elif op_[0] == 'HARVEST':
                    harv += 1
    return rows, eid, bad[0]


COLS = (['eid', 'seat', 'score', 'day']
        + ['me_' + c for c in CROPS] + ['me_' + a for a in ANIM]
        + ['me_hands', 'me_quad', 'me_money', 'me_free', 'me_weed']
        + ['mkinv_' + i for i in ITEMS] + ['px_' + i for i in ITEMS]
        + ['op_' + c for c in CROPS] + ['op_' + a for a in ANIM] + ['n_shops']
        + ['sold_' + i for i in ITEMS] + ['avgpx_' + i for i in ITEMS]
        + ['buy_wheat', 'buy_fert', 'planted', 'harvested'])

if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    L = [(e, s, sc) for e, s, sc, dt in TR.teacher_list(2700)]
    print('抽 %d 个顶尖席位 (%.0f-%.0f 分) 的计划轨迹' % (len(L), L[-1][2], L[0][2]), flush=True)
    R = []
    with Pool(8) as P:
        nbad = 0
        for rows, eid_, nb in P.imap_unordered(one, L):
            R.extend(rows)
            if nb:
                nbad += 1
                print('  ep%d 有 %d 条异形市场条目(已跳过)' % (eid_, nb), flush=True)
        print('异常局 %d / %d' % (nbad, len(L)))
    A = np.array(R, dtype=np.float64)
    assert A.shape[1] == len(COLS), (A.shape, len(COLS))
    np.savez_compressed(OUT + '/top_plans.npz', A=A, cols=np.array(COLS))
    print('-> %s/top_plans.npz  %d 行 (席位 %d x 天 %d), %d 列'
          % (OUT, len(A), len(set(map(tuple, A[:, :2]))), int(A[:, 3].max()) + 1, A.shape[1]))
