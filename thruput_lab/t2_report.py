# T2: 汇总 t1_prod.py 的 JSON -> 两张表.
import os, json, glob, collections
OUT = '/mnt/d/kaggle/kaggriculture/thruput_lab/out'
LBS = ['vN22a', 'v48', 'pk58', 'ik', 'r5s4']
CROPS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON']
ANIM = ['GOOSE', 'COW', 'SHEEP']
PROD_OF = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}
# 稳态日产能上限(MECHANICS ④): 鹅 1+1=2/天; 牛 (1+2)/2 天=1.5/天; 羊 (1+3)/3 天=1.333/天
CAP = {'GOOSE': 2.0, 'COW': 1.5, 'SHEEP': 4 / 3.0}

R = {}
for lb in LBS:
    fs = sorted(glob.glob(os.path.join(OUT, '%s_*.json' % lb)))
    R[lb] = [json.load(open(f)) for f in fs]

def m(lb, fn):
    v = [fn(r) for r in R[lb]]
    return sum(v) / max(1, len(v))

def g(d, k, dflt=0.0):
    return d.get(k, dflt) if isinstance(d, dict) else dflt

W = '%-30s' + ' %9s' * len(LBS)
Wf = '%-30s' + ' %9.1f' * len(LBS)
def row(name, fn, fmt=Wf):
    print(fmt % tuple([name] + [m(lb, fn) for lb in LBS]))
def hdr(t):
    print('\n' + t); print(W % tuple([''] + LBS))

print('=' * 96)
print('表 1  产量来源分解 (solo vs PASS, 4 seeds 1500000/037/074/111, 719 步, 均值)')
print('=' * 96)
hdr('--- 总量 ---')
row('units PRODUCED (含化肥)', lambda r: sum(r['tel']['produced_by_item'].values()))
row('units PRODUCED (不含化肥)', lambda r: sum(r['tel']['produced_by_item'].values()) - g(r['tel']['produced_by_item'], 'FERTILIZER'))
row('units SOLD', lambda r: sum(r['tel']['sold_by_item'].values()))
row('$ 期末', lambda r: r['money'])
row('$ 卖货收入', lambda r: r['tel']['sell_revenue'])
row('units 仓库溢出销毁', lambda r: r['tel']['shed_discarded_units'])

hdr('--- 作物: 播种数 (观测 FREE->PLANT) ---')
tot_plant = {}
for c in CROPS:
    row(c, lambda r, c=c: g(r['plant_by_crop'], c))
row('合计 播种', lambda r: sum(r['plant_by_crop'].values()))
row('  其中 变草死亡', lambda r: sum(r['death_by_crop'].values()))
row('  其中 活着被 DIG 掉', lambda r: g(r['ev'], 'DIG_LIVE_PLANT'))

hdr('--- 作物: 收获单位数 (telemetry produced) ---')
for c in CROPS:
    row(c, lambda r, c=c: g(r['tel']['produced_by_item'], c))
row('作物合计', lambda r: sum(g(r['tel']['produced_by_item'], c) for c in CROPS))

hdr('--- 作物: 每次播种的平均产出 (produced / plantings) ---')
for c in CROPS:
    row(c, lambda r, c=c: g(r['tel']['produced_by_item'], c) / max(1e-9, g(r['plant_by_crop'], c)))
row('全作物加权', lambda r: sum(g(r['tel']['produced_by_item'], c) for c in CROPS) / max(1e-9, sum(r['plant_by_crop'].values())))

hdr('--- 作物: 占地小时 (一株从种到消失) ---')
for c in CROPS:
    row(c + ' 均占地h', lambda r, c=c: g(r['lifespan'], c, [0, 0])[1])

hdr('--- 动物: 数量 (第 d 天正午) ---')
for dd in (5, 10, 15, 20, 25, 29):
    for a in ANIM:
        row('d%d %s' % (dd, a), lambda r, dd=dd, a=a: g(g(r['animals_day'], str(dd), {}), a))
hdr('--- 动物: 动物-日合计 / 产出 / 单位每动物-日 ---')
for a in ANIM:
    row(a + ' 动物-日', lambda r, a=a: g(r['animal_days'], a))
for a in ANIM:
    row(PROD_OF[a] + ' produced', lambda r, a=a: g(r['tel']['produced_by_item'], PROD_OF[a]))
for a in ANIM:
    row('%s 每动物-日 (上限%.2f)' % (PROD_OF[a], CAP[a]),
        lambda r, a=a: g(r['tel']['produced_by_item'], PROD_OF[a]) / max(1e-9, g(r['animal_days'], a)))
row('动物-日 合计', lambda r: sum(g(r['animal_days'], a) for a in ANIM))
row('动物产品 合计', lambda r: sum(g(r['tel']['produced_by_item'], PROD_OF[a]) for a in ANIM))
row('FERTILIZER produced', lambda r: g(r['tel']['produced_by_item'], 'FERTILIZER'))
row('化肥/动物-日 (上限1.0)', lambda r: g(r['tel']['produced_by_item'], 'FERTILIZER') / max(1e-9, sum(g(r['animal_days'], a) for a in ANIM)))

hdr('--- 动物: uptime (h23 观测, 动物-日口径) ---')
row('喂食覆盖 %', lambda r: 100.0 * g(r['fed_cov'], 'fed') / max(1e-9, g(r['fed_cov'], 'tot')))
row('照料覆盖 %', lambda r: 100.0 * g(r['fed_cov'], 'cared') / max(1e-9, g(r['fed_cov'], 'tot')))
row('逃跑次数', lambda r: sum(g(r['ev'], 'FLEE_' + a) for a in ANIM))
row('建栏 COOP', lambda r: g(r['ev'], 'BUILD_COOP'))
row('建栏 PASTURE', lambda r: g(r['ev'], 'BUILD_PASTURE'))
row('放置动物', lambda r: sum(g(r['ev'], 'PLACE_' + a) for a in ANIM))

hdr('--- 地块占用 (tile-hours, 只数已解锁格) ---')
for k in ['FREE', 'PLANT', 'WEED', 'PEN', 'ANIMAL']:
    row(k + ' tile-h', lambda r, k=k: g(r['tileh'], k))
row('已解锁 tile-h 合计', lambda r: r['unlocked_h'])
row('空地占比 %', lambda r: 100.0 * g(r['tileh'], 'FREE') / max(1e-9, r['unlocked_h']))
row('种着作物占比 %', lambda r: 100.0 * g(r['tileh'], 'PLANT') / max(1e-9, r['unlocked_h']))
row('杂草占比 %', lambda r: 100.0 * g(r['tileh'], 'WEED') / max(1e-9, r['unlocked_h']))
row('空栏占比 %', lambda r: 100.0 * g(r['tileh'], 'PEN') / max(1e-9, r['unlocked_h']))
row('空地-h 且手上有种子', lambda r: r['idle_h_seeds'])
row('每 PLANT tile-h 的产出', lambda r: sum(g(r['tel']['produced_by_item'], c) for c in CROPS) / max(1e-9, g(r['tileh'], 'PLANT')))

print()
print('=' * 96)
print('表 2  单位-小时会计')
print('=' * 96)
def uh(r, k): return g(r['unit_h'], k)
def tot_uh(r): return sum(r['unit_h'].values())
def mv(r): return sum(v for k, v in r['unit_h'].items() if k.startswith('MOVE'))
def ac(r): return sum(v for k, v in r['unit_h'].items() if k.startswith('ACT'))
hdr('--- 总账 ---')
row('单位-小时 合计', tot_uh)
row('  MOVE', mv)
row('  ACT', ac)
row('  PASS', lambda r: uh(r, 'PASS'))
row('MOVE 份额 %', lambda r: 100.0 * mv(r) / max(1e-9, tot_uh(r)))
row('ACT  份额 %', lambda r: 100.0 * ac(r) / max(1e-9, tot_uh(r)))
row('PASS 份额 %', lambda r: 100.0 * uh(r, 'PASS') / max(1e-9, tot_uh(r)))
row('工-日 (正午口径)', lambda r: sum(r['hands_noon'].values()))
row('雇工花费 $', lambda r: r['tel']['hire_paid'])

hdr('--- ACT 按种类 ---')
kinds = sorted({k[4:] for lb in LBS for r in R[lb] for k in r['unit_h'] if k.startswith('ACT:')},
               key=lambda k: -sum(m(lb, lambda r, k=k: uh(r, 'ACT:' + k)) for lb in LBS))
for k in kinds:
    row('ACT:' + k, lambda r, k=k: uh(r, 'ACT:' + k))

hdr('--- MOVE 按目的 ---')
mk = sorted({k[5:] for lb in LBS for r in R[lb] for k in r['unit_h'] if k.startswith('MOVE:')},
            key=lambda k: -sum(m(lb, lambda r, k=k: uh(r, 'MOVE:' + k)) for lb in LBS))
for k in mk:
    row('MOVE:' + k, lambda r, k=k: uh(r, 'MOVE:' + k))

hdr('--- 每趟平均路长 (小时) ---')
for k in ['WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'DROP', 'PLACE', 'PICKUP', 'FERTILIZE', 'DIG']:
    row(k, lambda r, k=k: g(r['trips'], k, [0, 0])[1])

hdr('--- 关键比值 ---')
def prod(r): return sum(r['tel']['produced_by_item'].values())
def prodx(r): return sum(r['tel']['produced_by_item'].values()) - g(r['tel']['produced_by_item'], 'FERTILIZER')
row('units / ACT-h', lambda r: prod(r) / max(1e-9, ac(r)))
row('units(ex-fert) / ACT-h', lambda r: prodx(r) / max(1e-9, ac(r)))
row('units / 单位-h', lambda r: prod(r) / max(1e-9, tot_uh(r)))
row('units(ex-fert) / 单位-h', lambda r: prodx(r) / max(1e-9, tot_uh(r)))
row('$ / 单位-h', lambda r: r['money'] / max(1e-9, tot_uh(r)))
row('生产性 ACT-h', lambda r: sum(uh(r, 'ACT:' + k) for k in ('WATER', 'HARVEST', 'PLANT', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER')))
row('物流 ACT-h (DROP/PICKUP/PLACE)', lambda r: sum(uh(r, 'ACT:' + k) for k in ('DROP', 'PICKUP', 'PLACE')))
row('物流 ACT+MOVE-h', lambda r: sum(uh(r, 'ACT:' + k) + uh(r, 'MOVE:' + k) for k in ('DROP', 'PICKUP', 'PLACE')))
row('units / 生产性 ACT-h', lambda r: prod(r) / max(1e-9, sum(uh(r, 'ACT:' + k) for k in ('WATER', 'HARVEST', 'PLANT', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER'))))

hdr('--- 发出的动作 vs 实际生效 (非法 no-op 检测) ---')
row('发出 PLANT 次数', lambda r: sum(v for k, v in r['emitted'].items() if k.startswith('PLANT')))
row('实际播种数', lambda r: sum(r['plant_by_crop'].values()))
row('PLANT 浪费率 %', lambda r: 100.0 * (1 - sum(r['plant_by_crop'].values()) / max(1e-9, sum(v for k, v in r['emitted'].items() if k.startswith('PLANT')))))
row('发出 HARVEST', lambda r: g(r['emitted'], 'HARVEST'))
row('实际收获事件', lambda r: sum(r['harv_ev'].values()))
row('发出 WATER', lambda r: g(r['emitted'], 'WATER'))
row('发出 DROP', lambda r: g(r['emitted'], 'DROP'))
row('发出 PLACE', lambda r: g(r['emitted'], 'PLACE'))
row('发出 PICKUP', lambda r: g(r['emitted'], 'PICKUP'))

hdr('--- 市场 ---')
mo = sorted({k for lb in LBS for r in R[lb] for k in r['mkt_orders']})
for k in mo:
    row('单 ' + k, lambda r, k=k: g(r['mkt_orders'], k))
row('每小时单数 均', lambda r: r['mkt_len_mean'])
row('满 10 单的小时数', lambda r: r['mkt_len_10'])
for k in ['refused_buy_seed', 'refused_buy_animal', 'refused_hire', 'refused_buy_product', 'refused_buy_land']:
    row(k, lambda r, k=k: r['tel'][k])
row('总支出 $', lambda r: r['tel']['total_spend'])

hdr('--- 各 item 卖出 (units) ---')
for it in ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']:
    row(it, lambda r, it=it: g(r['tel']['sold_by_item'], it))
hdr('--- 卖出 − 产出 (正 = 从市场买来转卖) ---')
for it in ['WHEAT', 'FERTILIZER']:
    row(it, lambda r, it=it: g(r['tel']['sold_by_item'], it) - g(r['tel']['produced_by_item'], it))
