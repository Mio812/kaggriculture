# 第一性单位经济学台: 一格作物从种到收, 花几个【单位工时】、产几件?
# 为什么是这个量: 0908 工时台账证明【劳动是唯一绑定约束】(7,466 小时两边完全相同, 我们只转化 53%)。
#   劳动绑定下正确的目标函数是 $/单位工时, 不是 $/格。这个量此前一次都没算过。
# 方法: 不推公式(易错), 用引擎当神谕 —— 农夫站定 (4,4)(引擎每晚把农夫重生到该格), 只操作脚下这一格,
#   其余单位与对手全 PASS。数【对这一格的动作数】与【收到的件数】。走路成本单独另算。
#
# ⛔ 第一版的两个台子 bug(已修, 记在这里防复发):
#   ① BUY_PRODUCT 买的肥进【仓库】(引擎 L665-667), 而 FERTILIZE 要求肥在【单位背包】
#      => 必须先 PICKUP。第一版所有施肥策略其实一次都没施成, $/动作 全是假数。
#   ② 「满窗浇水」策略只在产出窗口内浇, 跳过了窗口前的日子 => cu>=2 变草(引擎 _new_plant cu 初值 1)。
#      任何策略必须先满足【保命浇水】(至少隔日一次), 再谈产量。
# 引擎事实: _new_plant yield_units = 0 if ongoing else 1(麦/萝卜/瓜种下白送 1 件);
#   WATER 在 [ceil(myd/2), myd] 龄段 +1(施肥 +2), 封顶 max_yield; FERTILIZE 耗 1 件肥覆盖 day..day+2。
import os, sys, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import kagsim
import engine_feat as EF

CROPS = {
    'WHEAT':      dict(seed=10, fyd=2, myd=4, itv=0, maxy=6, ong=False),
    'CARROT':     dict(seed=20, fyd=2, myd=3, itv=0, maxy=4, ong=False),
    'MELON':      dict(seed=80, fyd=10, myd=12, itv=0, maxy=6, ong=False),
    'TOMATO':     dict(seed=50, fyd=8, myd=8, itv=1, maxy=4, ong=True),
    'STRAWBERRY': dict(seed=100, fyd=10, myd=10, itv=2, maxy=4, ong=True),
}
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
SHED_ADJ = (4, 4)


def run_tile(crop, last_day, water_days, fert_days, harvest_days, nfert, trace=False):
    """返回 (对该格的动作数, 收到件数, 结束原因)。PICKUP 肥也计入动作(它是真实工时)。"""
    g = kagsim.Game(2500001)
    acts = got = 0
    picked = 0
    why = 'ok'
    for step in range((last_day + 2) * 24):
        o = g.observe(0)
        d, h = o['day'], o['hour']
        f = o['farms'][0]
        fx, fy = f['farmer']
        t = f['tiles'][fy][fx]
        inv = ((o.get('private') or {}).get('inventories') or [{}])[0] or {}
        op = ['PASS']
        mk = []
        if step == 0:
            mk = [['BUY_SEED', crop, 1]] + ([['BUY_PRODUCT', 'FERTILIZER', nfert]] if nfert else [])
        elif d == 0 and h == 1:
            if t is None:
                op = ['PLANT', crop]; acts += 1
            else:
                why = 'plant_failed'; break
        elif isinstance(t, dict) and t.get('kind') == 'WEED':
            why = 'weeded_d%d' % d; break
        elif isinstance(t, dict) and t.get('kind') == 'PLANT':
            age = d - t.get('planted_day', d)
            yu = t.get('yield_units', 0) or 0
            if d in harvest_days and yu > 0 and h == 23:
                got += yu; op = ['HARVEST']; acts += 1
            elif nfert and picked < nfert and h == 1 and (fx, fy) == SHED_ADJ and inv.get('FERTILIZER', 0) == 0:
                op = ['PICKUP', 'FERTILIZER', nfert]; acts += 1; picked = nfert   # 肥在仓, 必须先取
            elif age in fert_days and t.get('fertilized_until_day', -1) < d and inv.get('FERTILIZER', 0) > 0 and h == 2:
                op = ['FERTILIZE']; acts += 1
            elif age in water_days and not t.get('watered_today', False) and h == 3:
                op = ['WATER']; acts += 1
            if trace and h in (1, 2, 3, 23):
                print('   d%02d h%02d yu=%s cu=%s fert_to=%s inv_f=%s -> %s'
                      % (d, h, yu, t.get('consecutive_unwatered'), t.get('fertilized_until_day'),
                         inv.get('FERTILIZER', 0), op[0]))
        g.step({'farmer': op, 'hands': [], 'market': mk}, PASS)
    return acts, got, why


def survival(last):
    """保命浇水: 种下当日必浇(cu 初值 1), 之后至少隔日一次。"""
    return set(range(0, last + 1, 2))


print('=== 单格生产的劳动账(农夫站定, 不含走路与买卖动作) ===')
print('%-11s %-24s %5s %5s %7s %9s   %s' % ('作物', '策略', '动作', '件数', '件/动作', '$/动作', '结束'))
ROWS = []
for crop, cd in CROPS.items():
    px = EF._price(crop, 10000)
    plans = []
    if not cd['ong']:
        ws = int(math.ceil(cd['myd'] / 2.0))
        win = list(range(ws, cd['myd'] + 1))
        plans.append(('种下即收(白送 1 件)', {0}, set(), {0}, 0))
        plans.append(('保命浇水', survival(cd['myd']), set(), {cd['myd']}, 0))
        plans.append(('保命+满窗浇水', survival(cd['myd']) | set(win), set(), {cd['myd']}, 0))
        plans.append(('保命+满窗+施肥', survival(cd['myd']) | set(win), set(win[::3]), {cd['myd']}, len(win[::3])))
    else:
        last = 26
        allw = set(range(0, last + 1))
        hv = set(range(cd['fyd'], last + 1, max(1, cd['itv'])))
        plans.append(('每日浇, 到点就收', allw, set(), hv, 0))
        plans.append(('每日浇+每 3 天施肥', allw, set(range(cd['fyd'], last + 1, 3)), hv,
                      len(range(cd['fyd'], last + 1, 3))))
    for name, wd, fd, hd, nf in plans:
        a, u, why = run_tile(crop, max(hd), wd, fd, hd, nf)
        if a == 0:
            continue
        cost = cd['seed'] + 100 * nf
        ROWS.append((crop, name, a, u, u / a, (u * px - cost) / a, px, why))
        print('%-11s %-24s %5d %5d %7.2f %9.1f   %s' % (crop, name, a, u, u / a, (u * px - cost) / a, why))

print()
print('=== 按 $/动作 排序(劳动绑定下的正确目标函数;基准价 = I0 处) ===')
for r in sorted([x for x in ROWS if x[7] == 'ok'], key=lambda x: -x[5]):
    print('  %-11s %-24s %8.1f $/动作   (%d 动作 -> %d 件 @ $%.0f)' % (r[0], r[1], r[5], r[2], r[3], r[6]))
