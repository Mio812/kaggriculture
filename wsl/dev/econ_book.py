# 数值底册: 从引擎源码直接推导的作物/动物经济学(零手写近似)
import sys, math
sys.path.insert(0, '/home/mio/kaggriculture')
import kaggriculture as K

def price_at(item, inv):
    p = K.MARKET_PARAMS[item]
    base, I0, T = p['base'], p['I0'], p['T']
    if inv >= I0:
        f, tgt = p['above_func'], p['above_target']
        amp = tgt * base / K._shape(f, T, T)
        val = base - amp * K._shape(f, inv - I0, T)
    else:
        f, tgt = p['below_func'], p['below_target']
        amp = tgt * base / K._shape(f, T, T)
        val = base + amp * K._shape(f, I0 - inv, T)
    return max(1.0, val)

def revenue_selling(item, n, start_inv=10000):
    # 逐单位卖出(引擎逐单位定价), 返回(总收入, 末价)
    inv = start_inv
    total = 0.0
    for _ in range(n):
        pr = price_at(item, inv)
        total += pr
        if pr > 1.0:
            inv += 1
    return total, price_at(item, inv)

print('=' * 100)
print('① 市场深度: 卖出N单位的累计收入 / 均价 / 卖完后价格 (从满库存10000起,不计城镇回血)')
print('%-11s %6s | %s' % ('产品', '基价', '  '.join('%18s' % ('卖%d' % n) for n in (30, 60, 120, 300))))
for item in ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL','FERTILIZER'):
    row = []
    for n in (30, 60, 120, 300):
        tot, endp = revenue_selling(item, n)
        row.append('%7.0f(均%3.0f→%3.0f)' % (tot, tot/n, endp))
    print('%-11s %6d | %s' % (item, K.MARKET_PARAMS[item]['base'], '  '.join(row)))

print()
print('=' * 100)
print('② 作物单格经济学 (浇水满勤,收在满产日;毛利=产量x基价-种子;不计施肥)')
print('%-11s %4s %5s %5s %5s | %8s %10s %10s' % ('作物','种子','首产','满产','产量','毛利/格','占格天数','毛利/格/天'))
for c, s in K.CROPS.items():
    base = K.MARKET_PARAMS[{'WHEAT':'WHEAT','CARROT':'CARROT','TOMATO':'TOMATO','STRAWBERRY':'STRAWBERRY','MELON':'MELON'}[c]]['base']
    if not s['ongoing']:
        # 一次性: 满产日收
        y = s['max_yield'] - 2 if c in ('WHEAT','CARROT') else s['max_yield']  # 无肥上限(麦4/萝卜3)
        if c == 'WHEAT': y = 4
        if c == 'CARROT': y = 3
        days = s['max_yield_day']
        profit = y * base - s['seed']
        print('%-11s %4d %5d %5d %5d | %8.0f %10d %10.1f' % (c, s['seed'], s['first_yield_day'], s['max_yield_day'], y, profit, days, profit/days))
    else:
        # ongoing: 4次计划产出(每次1,浇+肥=2)
        n_yields = 4
        last_day = s['first_yield_day'] + s['interval'] * (n_yields - 1) if s['interval'] else s['first_yield_day'] + n_yields - 1
        y = n_yields
        profit = y * base - s['seed']
        print('%-11s %4d %5d %5d %5d | %8.0f %10d %10.1f' % (c, s['seed'], s['first_yield_day'], last_day, y, profit, last_day, profit/last_day))

print()
print('=' * 100)
print('③ 动物单格经济学 (稳态;喂麦成本按自产麦的机会成本=基价25;化肥1/天/只)')
print('%-8s %5s %6s %5s | %10s %10s %10s %12s' % ('动物','买价','首产日','间隔','产品毛收/天','化肥收/天','麦成本/天','净收/格/天'))
FERT = K.MARKET_PARAMS['FERTILIZER']['base']
for a, s in K.ANIMALS.items():
    prod_base = K.MARKET_PARAMS[s['product']]['base']
    per_day = prod_base / max(s['interval'], 1)
    fert_day = FERT * 1.0
    feed = 25.0
    net = per_day + fert_day - feed
    payback = s['cost'] / net
    print('%-8s %5d %6d %5d | %10.1f %10.1f %10.1f %12.1f  (回本%.1f天)' % (a, s['cost'], s['first_yield_day'], s['interval'], per_day, fert_day, feed, net, payback))
