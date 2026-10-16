# -*- coding: utf-8 -*-
# 操作语义解剖(USER 0913:「你只看钱数, 每一步操作的意义没有深究」):
#   对指定玩家/席位的回放, 逐步读【观测 + 动作】, 把每个操作放回它发生时的局面里统计:
#   市场:每品种卖单的 小时分布 / 单张量 / 成交时价比基准 / 与商店抽货节拍(每 4 步)的相位 / 当时仓存;买单同理(饲料/种子/畜/肥)。
#   农场:收获时作物年龄与产量 · 浇水间隔 · 施肥对象与时机 · 入仓(DROP/PLACE 物品)小时与手持件数 · 取料 · 单位空转(PASS)· 每日雇工。
# 用法: python intent/ops_semantics.py <队名子串> [max_games] [out json]
import os, sys, re, glob, json, collections, statistics
from multiprocessing import Pool
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from market_model import MARKET
NAME = sys.argv[1]
MAXG = int(sys.argv[2]) if len(sys.argv) > 2 else 80
OUT = sys.argv[3] if len(sys.argv) > 3 else None
pat = re.compile(r'"TeamNames": \[([^\]]*)\]')
CROPS = {'WHEAT': dict(fyd=2, myd=4), 'CARROT': dict(fyd=2, myd=3), 'TOMATO': dict(fyd=8, myd=8), 'STRAWBERRY': dict(fyd=10, myd=10), 'MELON': dict(fyd=10, myd=12)}


def holdings(pv):
    h = dict(pv.get('shed') or {})
    for inv in (pv.get('inventories') or []):
        for k, v in (inv or {}).items():
            h[k] = h.get(k, 0) + (v or 0)
    return h


def one(args):
    f, name = args
    j = json.load(open(f)); st = j['steps']; names = j['info'].get('TeamNames') or []
    seats = [i for i, n in enumerate(names) if n and name in n]
    if not seats or len(st) < 720:
        return None
    s = seats[0]
    R = dict(sell=[], buy=[], harvest=[], water=[], fert=[], plant=[], deposit=[], pickup=[], idle=collections.Counter(), hires=collections.Counter(), units=collections.Counter(), n=1,
             bank=j.get('rewards', [0, 0])[s], won=int((j.get('rewards') or [0, 0])[s] > (j.get('rewards') or [0, 0])[1 - s]))
    last_water = {}
    for i in range(719):
        o = st[i][s].get('observation') or {}
        a = st[i + 1][s].get('action') or {}
        if not o:
            continue
        day, hour = i // 24, i % 24
        farm = o['farms'][s]; pv = o.get('private') or {}; prices = o['market']['prices']; minv = o['market']['inventory']
        shops = tuple(o.get('town', {}).get('unlocked_shops') or [])
        hold = holdings(pv); shed = pv.get('shed') or {}
        o2 = st[i + 1][s].get('observation') or {}
        p2 = (o2.get('market') or {}).get('prices') or {}
        for m in (a.get('market') or []):
            if not m:
                continue
            op = m[0]; item = m[1] if len(m) > 1 else ''; q = int(m[2]) if len(m) > 2 and str(m[2]).lstrip('-').isdigit() else 1
            if op == 'SELL':
                fill = max(0, min(q, int(hold.get(item, 0) or 0)))
                R['sell'].append((day, hour, item, q, fill, prices.get(item, 0) / MARKET[item][0] if item in MARKET else None, p2.get(item, 0) / MARKET[item][0] if item in MARKET else None, int(shed.get(item, 0) or 0), int(minv.get(item, 0) or 0), len(shops)))
            elif op in ('BUY_PRODUCT', 'BUY_SEED', 'BUY_ANIMAL', 'BUY_LAND'):
                R['buy'].append((day, hour, op, item, q, prices.get(item, 0) / MARKET[item][0] if item in MARKET else None, float(farm['money'])))
            elif op == 'HIRE':
                R['hires'][day] += 1
        units = [('F', farm['farmer'], a.get('farmer') or ['PASS'])] + [('H%d' % k, hp, (a.get('hands') or [])[k] if k < len(a.get('hands') or []) else ['PASS']) for k, hp in enumerate(farm.get('hands') or [])]
        invs = pv.get('inventories') or []
        for k, (uid, pos, op) in enumerate(units):
            R['units'][day] = max(R['units'][day], len(units))
            if not op or op[0] == 'PASS':
                R['idle'][day] += 1
                continue
            x, y = int(pos[0]), int(pos[1])
            t = farm['tiles'][y][x] if 0 <= y < 10 and 0 <= x < 10 else None
            crop = t.get('crop') if isinstance(t, dict) else None
            age = (day - int(t.get('planted_day', day))) if isinstance(t, dict) and t.get('planted_day') is not None else None
            carried = sum(v or 0 for v in (invs[k] or {}).values()) if k < len(invs) else 0
            if op[0] == 'HARVEST':
                R['harvest'].append((crop or (t.get('animal') if isinstance(t, dict) else None), age, int(t.get('yield_units', 0) or 0) if isinstance(t, dict) else 0, hour))
            elif op[0] == 'WATER' and crop:
                key = (x, y)
                R['water'].append((crop, age, int(t.get('consecutive_unwatered', 0) or 0), hour, day - last_water.get(key, day)))
                last_water[key] = day
            elif op[0] == 'FERTILIZE':
                R['fert'].append((crop, age, hour))
            elif op[0] == 'PLANT':
                R['plant'].append((op[1] if len(op) > 1 else '?', hour, day))
            elif op[0] in ('DROP', 'PLACE') and (x, y) in ((4, 4), (5, 4), (4, 5), (5, 5)):
                R['deposit'].append((hour, carried, op[1] if len(op) > 1 else 'ALL'))
            elif op[0] == 'PICKUP':
                R['pickup'].append((hour, op[1] if len(op) > 1 else '?'))
    return R


def merge(rs):
    M = dict(sell=[], buy=[], harvest=[], water=[], fert=[], plant=[], deposit=[], pickup=[], idle=collections.Counter(), hires=collections.Counter(), units=collections.Counter(), n=0, banks=[], wons=0)
    for r in rs:
        if not r:
            continue
        for k in ('sell', 'buy', 'harvest', 'water', 'fert', 'plant', 'deposit', 'pickup'):
            M[k] += r[k]
        for k in ('idle', 'hires', 'units'):
            M[k].update(r[k])
        M['n'] += 1; M['banks'].append(r['bank']); M['wons'] += r['won']
    return M


def hist(xs, bins):
    c = collections.Counter(min(b for b in bins if x <= b) if x <= bins[-1] else bins[-1] for x in xs)
    return ' '.join('≤%s:%d%%' % (b, round(100.0 * c[b] / max(1, len(xs)))) for b in bins if c[b])


if __name__ == '__main__':
    files = []
    for f in sorted(glob.glob('/mnt/d/kaggle/data/daily/*.json')):
        with open(f, 'rb') as fh:
            head = fh.read(6000).decode('utf-8', 'ignore')
        m = pat.search(head)
        if m and NAME in m.group(1):
            files.append(f)
    files = files[-MAXG:]
    P = Pool(8, maxtasksperchild=10); rs = P.map(one, [(f, NAME) for f in files], chunksize=2); P.close(); P.join()
    M = merge(rs); n = M['n']
    print('== %s:%d 局, 胜 %.0f%%, 终局中位 %.0f' % (NAME, n, 100.0 * M['wons'] / max(1, n), statistics.median(M['banks']) if M['banks'] else 0))
    print('-- 卖单(每局均张数 / 单张成交量中位 / 成交时价比基准中位 / 卖单小时相位:hour%%4 分布 / 卖时仓存中位)')
    by = collections.defaultdict(list)
    for e in M['sell']:
        by[e[2]].append(e)
    for item, es in sorted(by.items(), key=lambda kv: -len(kv[1])):
        fills = [e[4] for e in es if e[4] > 0]; ratios = [e[5] for e in es if e[5]]; phase = collections.Counter(e[1] % 4 for e in es); sheds = [e[7] for e in es]
        hours = collections.Counter(e[1] for e in es)
        print('   %-10s %5.1f 张/局 | 量中位 %3.0f(≥1 张 %d%%) | 价比 %.2f | 相位 %s | 仓存中位 %3.0f | 高峰小时 %s' % (item, len(es) / n, statistics.median(fills) if fills else 0, round(100.0 * len(fills) / len(es)), statistics.median(ratios) if ratios else 0,
              ' '.join('%d:%d%%' % (k, round(100.0 * v / len(es))) for k, v in sorted(phase.items())), statistics.median(sheds) if sheds else 0, [h for h, _c in hours.most_common(4)]))
    print('-- 买单(每局张数 / 量中位 / 小时高峰 / 买时价比基准)')
    byb = collections.defaultdict(list)
    for e in M['buy']:
        byb[(e[2], e[3])].append(e)
    for key, es in sorted(byb.items(), key=lambda kv: -len(kv[1]))[:10]:
        hours = collections.Counter(e[1] for e in es); ratios = [e[5] for e in es if e[5]]
        print('   %-24s %5.1f 张/局 | 量中位 %3.0f | 小时高峰 %s | 价比 %s' % ('%s %s' % key, len(es) / n, statistics.median([e[4] for e in es]), [h for h, _c in hours.most_common(4)], ('%.2f' % statistics.median(ratios)) if ratios else '-'))
    print('-- 收获:作物 → 收获年龄分布 / 产量中位 / 小时高峰')
    byh = collections.defaultdict(list)
    for e in M['harvest']:
        byh[e[0]].append(e)
    for crop, es in sorted(byh.items(), key=lambda kv: -len(kv[1])):
        ages = collections.Counter(e[1] for e in es if e[1] is not None); hours = collections.Counter(e[3] for e in es)
        print('   %-10s %5.1f 次/局 | 年龄 %s | 产量中位 %.0f | 小时高峰 %s' % (str(crop), len(es) / n, ' '.join('%s:%d%%' % (a, round(100.0 * c / len(es))) for a, c in sorted(ages.items())[:8]), statistics.median([e[2] for e in es]), [h for h, _c in hours.most_common(3)]))
    print('-- 浇水:作物 → 次/局 / 浇时年龄分布 / 上次浇水间隔(天)分布 / 浇时已连续未浇')
    byw = collections.defaultdict(list)
    for e in M['water']:
        byw[e[0]].append(e)
    for crop, es in sorted(byw.items(), key=lambda kv: -len(kv[1])):
        ages = collections.Counter(e[1] for e in es if e[1] is not None); gaps = collections.Counter(e[4] for e in es); dry = collections.Counter(e[2] for e in es)
        print('   %-10s %5.1f 次/局 | 年龄 %s | 间隔 %s | 未浇 %s' % (crop, len(es) / n, ' '.join('%s:%d%%' % (a, round(100.0 * c / len(es))) for a, c in sorted(ages.items())[:13]), ' '.join('%s:%d%%' % (g, round(100.0 * c / len(es))) for g, c in sorted(gaps.items())[:5]), ' '.join('%s:%d%%' % (g, round(100.0 * c / len(es))) for g, c in sorted(dry.items()))))
    print('-- 施肥:作物 → 次/局 / 年龄分布')
    byf = collections.defaultdict(list)
    for e in M['fert']:
        byf[e[0]].append(e)
    for crop, es in sorted(byf.items(), key=lambda kv: -len(kv[1])):
        ages = collections.Counter(e[1] for e in es if e[1] is not None)
        print('   %-10s %5.1f 次/局 | 年龄 %s' % (str(crop), len(es) / n, ' '.join('%s:%d%%' % (a, round(100.0 * c / len(es))) for a, c in sorted(ages.items())[:12])))
    dep_h = collections.Counter(e[0] for e in M['deposit']); carried = [e[1] for e in M['deposit']]
    print('-- 入仓(DROP/PLACE 在仓核):%.1f 次/局 | 小时分布 %s | 入仓时手持中位 %.0f' % (len(M['deposit']) / n, ' '.join('%d:%d%%' % (h, round(100.0 * c / max(1, len(M['deposit'])))) for h, c in sorted(dep_h.items()) if c / max(1, len(M['deposit'])) >= 0.04), statistics.median(carried) if carried else 0))
    pk = collections.Counter(e[1] for e in M['pickup'])
    print('-- 取料:%.1f 次/局 | 物品 %s' % (len(M['pickup']) / n, dict(pk.most_common(6))))
    idle_rate = sum(M['idle'].values()) / max(1, sum(M['units'][d] * 24 for d in M['units']))
    print('-- 空转:PASS 占单位·步 %.0f%% | 雇工/日中位 %.0f(d0 %.1f, d1-5 %.1f, d6-12 %.1f, d13+ %.1f)' % (100 * idle_rate, statistics.median(list(M['hires'].values())) if M['hires'] else 0, M['hires'][0] / n, sum(M['hires'][d] for d in range(1, 6)) / (5.0 * n), sum(M['hires'][d] for d in range(6, 13)) / (7.0 * n), sum(M['hires'][d] for d in range(13, 30)) / (17.0 * n)))
    pl = collections.Counter((e[0]) for e in M['plant']); ph = collections.Counter(e[1] for e in M['plant'])
    print('-- 种植:%.1f 次/局 | 作物 %s | 小时高峰 %s' % (len(M['plant']) / n, dict(pl.most_common(5)), [h for h, _c in ph.most_common(4)]))
    if OUT:
        json.dump({k: (v if not isinstance(v, collections.Counter) else dict(v)) for k, v in M.items()}, open(OUT, 'w'))
