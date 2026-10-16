# 每个动作的时间收益(0904, USER:「每一步操作的时间收益你没有读完全」): 按引擎规则闭式算出每类动作在给定日/价格下的边际件数与边际钱,
# 并与我方 _V/_P 里的估值对照, 找出被系统性低估/高估的动作。用法: python action_value.py [DAY=15]
import sys, re
DAY = int(sys.argv[1]) if len(sys.argv) > 1 else 15
# 引擎常量(sim.hpp 直读)
ANIM = {'GOOSE': dict(cost=300, first=4, interval=1, max_held=4, product='EGG', per=1.0),
        'COW': dict(cost=400, first=8, interval=2, max_held=6, product='MILK', per=0.5),
        'SHEEP': dict(cost=500, first=6, interval=3, max_held=6, product='WOOL', per=1 / 3)}
# 典型价格(3 城 d15 观测均值; 可改)
PX = {'MILK': 133, 'WOOL': 183, 'EGG': 57, 'STRAWBERRY': 130, 'MELON': 183, 'WHEAT': 42, 'TOMATO': 87, 'FERTILIZER': 50, 'CARROT': 45}
rows = []
# --- 作物类 ---
# 莓: 产出夜(龄 9/11/13/15) 浇水 => +1 件; 浇水+施肥 => +2 件. 施肥 fertilized_until = day+2 覆盖 2 个连续日, 但产出夜隔一天 => 一次施肥只覆盖 1 个产出夜.
rows.append(('WATER 莓(产出夜)', 1 * PX['STRAWBERRY'], '1 件莓 = $%d' % PX['STRAWBERRY']))
rows.append(('FERTILIZE 莓(产出夜, 已浇)', 1 * PX['STRAWBERRY'] - PX['FERTILIZER'], '再 +1 件莓, 减 1 件肥的机会成本'))
rows.append(('WATER 莓(非产出夜)', 0, '只防死: 连续 2 未浇成草'))
# 麦: 龄 2-4 每浇 +1(施肥 +2), 上限 6; 种下即 1 件
rows.append(('WATER 麦(窗内)', 1 * PX['WHEAT'], '1 件麦'))
rows.append(('FERTILIZE 麦(窗内)', 1 * PX['WHEAT'] - PX['FERTILIZER'], '再 +1 件麦, 减肥'))
rows.append(('PLANT 麦', 3 * PX['WHEAT'] - 10, '典型收 3 件 − 种子 $10(占地 3 天)'))
rows.append(('HARVEST 麦(3 件)', 3 * PX['WHEAT'], '一次收 3 件'))
# 瓜: 窗内每浇 +1(施肥 +2), 上限 6
rows.append(('WATER 瓜(窗内)', 1 * PX['MELON'], '1 件瓜'))
rows.append(('HARVEST 瓜(6 件)', 6 * PX['MELON'], '一次收 6 件'))
rows.append(('HARVEST 莓(4 件)', 4 * PX['STRAWBERRY'], '一次收满 4 件'))
# --- 畜牧类 ---
for sp, d in ANIM.items():
    p = PX[d['product']]
    rows.append(('FEED %s' % sp, d['per'] * p, '每日 %.2f 件%s(不喂当日产出为 0 且照料奖励清零)' % (d['per'], d['product'])))
    rows.append(('CARE %s(当日已喂)' % sp, d['per'] * p, '下一次产出 +1 件 = 每日摊 %.2f 件' % d['per']))
    rows.append(('COLLECT_FERT %s' % sp, PX['FERTILIZER'], '每日 1 件肥 = $%d' % PX['FERTILIZER']))
    rows.append(('HARVEST %s(满仓)' % sp, d['max_held'] * p, '一次取 %d 件' % d['max_held']))
# --- 物流/其它 ---
rows.append(('PICKUP(1 步, n 件)', 0, '本身不产钱: 价值 = 让后续 n 次施肥/喂料成为可能'))
rows.append(('DROP(1 步)', 0, '本身不产钱: 让货能被卖; 夜里自动入仓 ⇒ 只有当天要卖才值'))
rows.append(('DIG(1 步)', 3 * PX['WHEAT'] - 10, '腾出 1 格 ⇒ 后续可种麦(净 $%d)' % (3 * PX['WHEAT'] - 10)))
rows.append(('MOVE(1 步)', 0, '纯成本'))
rows.append(('PASS', 0, '纯浪费'))
print('=== 每动作边际收益(d%d 典型价, 单位: $/次) ===' % DAY)
for name, v, note in sorted(rows, key=lambda r: -r[1]):
    print('%-26s %7.0f   %s' % (name, v, note))
# --- 与我方估值对照 ---
try:
    s = open('/home/mio/kaggriculture/dev/vN13g.py', encoding='utf-8').read()
    V = eval(re.search(r'^_V = (\{.*\})$', s, flags=re.M).group(1)); P = eval(re.search(r'^_P = (\{.*\})$', s, flags=re.M).group(1))
    print('\n=== 我方估值(_V/_P)与真实边际的比值 ===')
    cmp = [('WATER 莓(产出夜)', PX['STRAWBERRY'], '按 p_straw 计, ×1'),
           ('FERTILIZE 莓', V['fert_k'] * PX['STRAWBERRY'] * 2.0 - PX['FERTILIZER'], '代码: fert_k×p×2−p_fert = %.0f, 真实 %.0f' % (V['fert_k'] * PX['STRAWBERRY'] * 2.0 - PX['FERTILIZER'], PX['STRAWBERRY'] - PX['FERTILIZER'])),
           ('FEED', V['feed'], '代码常数 %.0f, 真实 牛 %.0f / 羊 %.0f / 鹅 %.0f' % (V['feed'], 0.5 * PX['MILK'], PX['WOOL'] / 3, PX['EGG'])),
           ('CARE', V['care_k'] * V['feed'], '代码 care_k×feed = %.0f, 真实同 FEED 量级' % (V['care_k'] * V['feed'])),
           ('COLLECT', V['collect_min'], '代码下限 %.0f, 真实 %.0f' % (V['collect_min'], PX['FERTILIZER'])),
           ('DIG', V['dig'], '代码 %.0f, 真实 %.0f' % (V['dig'], 3 * PX['WHEAT'] - 10)),
           ('WATER 闲置', V['water'], '代码 %.0f(非产出夜真实 0, 只防死)' % V['water']),
           ('PLANT 麦', V['plant_wheat'], '代码 %.0f, 真实 %.0f' % (V['plant_wheat'], 3 * PX['WHEAT'] - 10)),
           ('PLANT 莓', V['plant_straw'], '代码 %.0f, 真实 4 次产出 ≈ %.0f(需 8-16 天)' % (V['plant_straw'], 4 * 2 * PX['STRAWBERRY'])),
           ('走步成本', V['walk'], '代码 %.0f/步' % V['walk'])]
    for n, v, note in cmp: print('%-16s %8.0f   %s' % (n, v, note))
except Exception as e:
    print('对照失败:', e)
