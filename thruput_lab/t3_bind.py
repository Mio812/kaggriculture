# T3: 逐日追踪 —— 播种到底被什么卡住(种子? 空地? 竞价?)
import os, json, glob, collections
OUT = '/mnt/d/kaggle/kaggriculture/thruput_lab/out'
LBS = ['vN22a', 'v48', 'pk58', 'ik', 'r5s4']
R = {lb: [json.load(open(f)) for f in sorted(glob.glob(os.path.join(OUT, '%s_*.json' % lb)))] for lb in LBS}

def mday(lb, d, fn):
    v = [fn(r, str(d)) for r in R[lb]]
    return sum(v) / max(1, len(v))

print('=== 每日播种数(全作物) ===')
print('%-7s %s' % ('day', ' '.join('%5d' % d for d in range(30))))
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: sum(r['plant_by_day'].get(d, {}).values())) for d in range(30))))
print()
print('=== 每日 WHEAT 播种数 ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: r['plant_by_day'].get(d, {}).get('WHEAT', 0)) for d in range(30))))
print()
print('=== 正午 手上 WHEAT 种子 ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: r['seeds_day'].get(d, {}).get('WHEAT', 0)) for d in range(30))))
print()
print('=== 正午 手上 全部种子 ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: sum(r['seeds_day'].get(d, {}).values())) for d in range(30))))
print()
print('=== 正午 钱 ($k) ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % (mday(lb, d, lambda r, d: r['money_day'].get(d, 0)) / 1000.0) for d in range(30))))
print()
print('=== 正午 工数 ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: r['hands_noon'].get(d, 0)) for d in range(30))))
print()
print('=== 正午 牛+羊+鹅 ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.1f' % mday(lb, d, lambda r, d: sum(r['animals_day'].get(d, {}).values())) for d in range(30))))
print()
print('=== 累计 produced (作物, 不含动物/化肥) ===')
CR = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.0f' % mday(lb, d, lambda r, d: sum(r['tel_day'].get(d, {}).get(c, 0) for c in CR)) for d in range(30))))
print()
print('=== 累计 produced WHEAT ===')
for lb in LBS:
    print('%-7s %s' % (lb, ' '.join('%5.0f' % mday(lb, d, lambda r, d: r['tel_day'].get(d, {}).get('WHEAT', 0)) for d in range(30))))
print()
print('=== tile-hour 分配到各作物 (播种数 x 均占地h) ===')
print('%-7s %9s %9s %9s %9s %9s %9s' % ('', 'WHEAT', 'CARROT', 'TOMATO', 'STRAW', 'MELON', '合计'))
for lb in LBS:
    row = []
    for c in CR:
        v = [r['plant_by_crop'].get(c, 0) * r['lifespan'].get(c, [0, 0])[1] for r in R[lb]]
        row.append(sum(v) / len(v))
    print('%-7s %9.0f %9.0f %9.0f %9.0f %9.0f %9.0f' % tuple([lb] + row + [sum(row)]))
print()
print('=== 每 tile-hour 的作物产出 (units per crop tile-hour) ===')
for lb in LBS:
    a = sum(sum(r['tel']['produced_by_item'].get(c, 0) for c in CR) for r in R[lb]) / len(R[lb])
    b = sum(r['tileh'].get('PLANT', 0) for r in R[lb]) / len(R[lb])
    print('%-7s 作物产出 %6.1f / PLANT tile-h %7.0f = %.5f' % (lb, a, b, a / b))
print()
print('=== 单作物 units / tile-hour (效率排序) ===')
for lb in LBS:
    parts = []
    for c in CR:
        p = sum(r['plant_by_crop'].get(c, 0) for r in R[lb]) / len(R[lb])
        u = sum(r['tel']['produced_by_item'].get(c, 0) for r in R[lb]) / len(R[lb])
        h = sum(r['lifespan'].get(c, [0, 0])[1] for r in R[lb]) / len(R[lb])
        if p > 0: parts.append('%s %.4f' % (c[:5], u / max(1e-9, p * h)))
    print('%-7s %s' % (lb, '  '.join(parts)))
