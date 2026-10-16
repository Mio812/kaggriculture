# 收入分解仪: 机制级归因一个席位的钱从哪来(逐产品收入=卖单×当步市场价) + 关键运营率
# 用法: python revenue_decomp.py replay.json seat [tag]
import json, sys, math
from collections import Counter, defaultdict

I0 = 10000
MKT = {
    'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70),
    'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60), 'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60),
    'MELON': (250, 300, 'log', 0.20, 'sq', 3.60), 'EGG': (50, 332, 'hinge', 0.40, 'log', 0.20),
    'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60), 'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20),
    'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40),
}
def shape(f, x, T=None):
    x = max(0.0, x)
    if f == 'linear': return x
    if f == 'sq': return x * x
    if f == 'sqrt': return math.sqrt(x)
    if f == 'log': return math.log(1.0 + x)
    if f == 'hinge':
        if not T or T <= 0: return x
        u = x / T
        return u + 8.0 * max(0.0, u - 1.0) ** 2
    return x
def price(item, inv):
    b, T, bf, bt, af, at = MKT[item]
    if inv >= I0: v = b - at * b / shape(af, T, T) * shape(af, inv - I0, T)
    else: v = b + bt * b / shape(bf, T, T) * shape(bf, I0 - inv, T)
    return max(1.0, v)

fp, ti = sys.argv[1], int(sys.argv[2])
tag = sys.argv[3] if len(sys.argv) > 3 else fp.split('/')[-1]
rep = json.load(open(fp))
rev = Counter(); units = Counter(); spend = Counter()
ops = Counter(); tile_days = Counter(); anim_days = Counter()
for si, st in enumerate(rep['steps']):
    ob = st[0]['observation']
    mk = ob['market']['inventory']
    a = st[ti].get('action')
    if isinstance(a, dict):
        for mo in a.get('market') or []:
            if not mo: continue
            q = int(mo[2]) if len(mo) > 2 else 1
            if mo[0] == 'SELL' and mo[1] in MKT:
                inv = mk.get(mo[1], I0)
                # 逐单位走价(近似: 忽略同步他方交易)
                r = 0.0
                for u in range(q):
                    p = price(mo[1], inv + u)
                    r += p
                rev[mo[1]] += r; units[mo[1]] += q
            elif mo[0] == 'BUY_PRODUCT' and mo[1] in MKT:
                inv = mk.get(mo[1], I0)
                c = sum(price(mo[1], max(0, inv - u)) for u in range(q))
                spend['买' + mo[1]] += c
            elif mo[0] == 'BUY_ANIMAL':
                spend['买动物'] += {'COW': 400, 'SHEEP': 500, 'GOOSE': 300}.get(mo[1], 400) * q
            elif mo[0] == 'BUY_SEED':
                spend['买种'] += {'WHEAT': 10, 'STRAWBERRY': 100, 'MELON': 80, 'CARROT': 20, 'TOMATO': 50}.get(mo[1], 50) * q
            elif mo[0] == 'HIRE':
                spend['雇工'] += 0  # 工资在引擎内扣, 无法从订单直接算, 用局末推
        for op in [a.get('farmer')] + list(a.get('hands') or []):
            if op: ops[op[0]] += 1
    if si % 24 == 23:
        farm = ob['farms'][ti]
        for row in farm['tiles']:
            for t in row:
                if isinstance(t, dict):
                    if t.get('kind') == 'PLANT': tile_days[t.get('crop', '?')] += 1
                    elif t.get('animal'): anim_days[t.get('animal')] += 1
final = (rep.get('rewards') or [0, 0])[ti]
print('==== %s seat%d 终局$%.0f ====' % (tag, ti, final or 0))
print('收入(估): ' + '  '.join('%s $%.0f(%du,均$%.0f)' % (k, v, units[k], v / max(1, units[k]))
      for k, v in rev.most_common()))
print('支出(估): ' + '  '.join('%s $%.0f' % (k, v) for k, v in spend.most_common()))
tot = sum(rev.values())
print('总售入$%.0f | 田日: %s | 畜日: %s' % (tot,
      dict(tile_days.most_common(4)), dict(anim_days.most_common())))
print('op: CARE %d  FERTILIZE %d  WATER %d  HARVEST %d  PASS %d  MOVE %d' % (
    ops['CARE'], ops['FERTILIZE'], ops['WATER'], ops['HARVEST'], ops['PASS'],
    sum(ops[d] for d in ('NORTH', 'SOUTH', 'EAST', 'WEST'))))
