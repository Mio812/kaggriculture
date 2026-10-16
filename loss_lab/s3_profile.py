# -*- coding: utf-8 -*-
"""S3: 逐局对照画像 —— 「他们做了什么我们没做」。

(a) 逐品 产/卖/收入/均价      (b) 支出分类(telemetry 精确差分 + 订单归因)
(c) 逐日农场态(正午): 牛/羊/鹅、按作物的株数、工数、象限、钱
(d) 单位-小时账(p1_walk 口径): MOVE/ACT/PASS 份额、ACT 按种类、每种 ACT 的走路小时、仓格趟/日
(e) 卖出时钟: 逐品的小时直方图; 市场价路径 + 双方逐日卖量
(f) 开局现金轨迹(前 5 天逐小时)
"""
import json
import os
import pickle
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from s2_econ import analyse

EPS = ['105870797', '105828238', '105827275', '105820809']
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
SHED = core.SHED


def unit_hours(R, H):
    """p1_walk 口径的单位-小时账。返回 per-seat dict。"""
    out = []
    for s in (0, 1):
        uh = Counter()
        trips = defaultdict(list)
        shed_trips = defaultdict(list)
        acts_by_day = defaultdict(Counter)
        pending = {}
        for t in range(core.STEPS):
            rec = H[t]
            if rec['hour'] == 0:
                pending = {}
            act = R['a'][s][t]
            if not isinstance(act, dict):
                continue
            ops = [act.get('farmer')] + list(act.get('hands') or [])
            pos = rec['pos'][s]
            for ui, u in enumerate(ops):
                if not u:
                    uh['PASS'] += 1
                    pending.pop(ui, None)
                    continue
                k = u[0]
                if k in MOVES:
                    pending[ui] = pending.get(ui, 0) + 1
                elif k == 'PASS':
                    n = pending.pop(ui, 0)
                    uh['PASS'] += 1
                    if n:
                        uh['MOVE:ABORTED'] += n
                        trips['ABORTED'].append(n)
                else:
                    n = pending.pop(ui, 0)
                    uh['ACT:' + k] += 1
                    acts_by_day[rec['day']][k] += 1
                    if n:
                        uh['MOVE:' + k] += n
                        trips[k].append(n)
                    else:
                        trips[k].append(0)
                    if ui < len(pos) and pos[ui] in SHED:
                        shed_trips[k].append(n)
        for ui, n in pending.items():
            uh['MOVE:UNRESOLVED'] += n
        out.append({'uh': uh, 'trips': dict(trips), 'shed': dict(shed_trips), 'acts_by_day': acts_by_day})
    return out


def farm_state(rec, s):
    """从 tiles 数出畜群/作物株数。"""
    anim = Counter()
    crop = Counter()
    fert_ready = 0
    unwatered = 0
    for row in rec['tiles'][s]:
        for t in row:
            if not isinstance(t, dict):
                continue
            if t.get('kind') == 'PASTURE':
                anim[t.get('animal') or '?'] += 1
                if t.get('fertilizer_available'):
                    fert_ready += 1
            elif t.get('kind') == 'PLANT':
                crop[t.get('crop') or '?'] += 1
                if not t.get('watered_today'):
                    unwatered += 1
    return anim, crop, fert_ready, unwatered


def spend_split(R, H, s):
    """逐小时把 total_spend 差分归到类别。 hire 用 hire_paid 精确; 其余按订单模型摊, 残差单列。"""
    cat = Counter()
    for t in range(core.STEPS):
        rec = H[t]
        ds = rec['d'][s]['total_spend']
        dh = rec['d'][s]['hire_paid']
        cat['HIRE'] += dh
        rest = ds - dh
        if abs(rest) < 1e-9:
            continue
        act = R['a'][s][t]
        kinds = Counter()
        seedc = animc = 0.0
        prodbuy = Counter()
        landn = 0
        if isinstance(act, dict):
            for o in (act.get('market') or [])[:10]:
                if not o:
                    continue
                try:
                    q = int(o[2]) if len(o) > 2 else 1
                except Exception:
                    q = 1
                if o[0] == 'BUY_SEED':
                    seedc += core.SEED_COST.get(o[1], 50) * q
                    kinds['SEED'] += 1
                elif o[0] == 'BUY_ANIMAL':
                    animc += core.ANIMAL_COST.get(o[1], 400) * q
                    kinds['ANIMAL'] += 1
                elif o[0] == 'BUY_PRODUCT':
                    prodbuy[o[1]] += q
                    kinds['PRODUCT'] += 1
                elif o[0] == 'BUY_LAND':
                    landn += 1
                    kinds['LAND'] += 1
        if len(kinds) == 1:
            k = list(kinds)[0]
            if k == 'PRODUCT':
                for it, q in prodbuy.items():
                    cat['BUY_' + it] += rest * 1.0  # 单品时全部归它
                if len(prodbuy) > 1:
                    cat['BUY_MIXED'] += 0
            else:
                cat[k] += rest
        elif not kinds:
            cat['OTHER/UNORDERED'] += rest
        else:
            # 混合小时: 用模型价把种/畜/地扣掉, 残差算产品买
            est = seedc + animc
            cat['SEED'] += min(seedc, max(0.0, rest))
            cat['ANIMAL'] += min(animc, max(0.0, rest - seedc))
            r2 = rest - seedc - animc
            if abs(r2) > 1e-9:
                if prodbuy:
                    for it in prodbuy:
                        cat['BUY_' + it] += r2
                        break
                else:
                    cat['LAND?'] += r2
    return cat


def sell_clock(R, H, s):
    """逐品卖出的小时直方图 + 逐日卖量。"""
    hh = defaultdict(Counter)
    dd = defaultdict(Counter)
    for t in range(core.STEPS):
        rec = H[t]
        for it, q in rec['d'][s]['sold_by_item'].items():
            hh[it][rec['hour']] += q
            dd[it][rec['day']] += q
    return hh, dd


def main():
    for ep in EPS:
        A = analyse(ep)
        R, out, H, me, op = A['R'], A['out'], A['H'], A['me'], A['op']
        L = {me: 'OURS', op: 'THEM'}
        print('#' * 118)
        print('EP %s seed %d | OURS seat%d $%.0f | THEM seat%d "%s" $%.0f | delta %+.0f' % (
            ep, R['seed'], me, out['money'][me], op, R['names'][op], out['money'][op],
            out['money'][me] - out['money'][op]))
        print('  town shops unlocked (final): %s' % (H[-1]['shops'],))

        # (b) 支出
        print('\n-- (b) 支出分类 (telemetry total_spend 精确差分归因) --')
        for s in (me, op):
            cs = spend_split(R, H, s)
            tot = out['tel'][s]['total_spend']
            print('  %-5s total $%-8.0f  %s' % (L[s], tot,
                                                '  '.join('%s $%.0f' % (k, v) for k, v in cs.most_common() if abs(v) > 1)))

        # (c) 逐日农场态
        print('\n-- (c) 逐日正午农场态: 钱 | 牛/羊/鹅 | 麦/萝/番/莓/瓜 | 工 | 象限 --')
        noon = {r['day']: r for r in H if r['hour'] == 12}
        print('  %-4s | %s' % ('day', ' | '.join('%-46s' % L[s] for s in (me, op))))
        for d in range(30):
            r = noon.get(d)
            if not r or 'tiles' not in r:
                continue
            cells = []
            for s in (me, op):
                an, cr, fr, uw = farm_state(r, s)
                cells.append('$%6.0f %2d/%2d/%2d %3d/%2d/%2d/%3d/%2d h%2d q%d' % (
                    r['money'][s], an['COW'], an['SHEEP'], an['GOOSE'],
                    cr['WHEAT'], cr['CARROT'], cr['TOMATO'], cr['STRAWBERRY'], cr['MELON'],
                    r['nhands'][s], len(r['quads'][s])))
            print('  d%-3d | %s' % (d, ' | '.join(cells)))

        # (d) 单位-小时
        print('\n-- (d) 单位-小时账 (p1_walk 口径) --')
        U = unit_hours(R, H)
        allk = set(U[0]['uh']) | set(U[1]['uh'])
        print('  %-22s %10s %10s' % ('类别', L[me], L[op]))
        for k in sorted(allk, key=lambda k: -(U[me]['uh'][k] + U[op]['uh'][k])):
            if U[me]['uh'][k] + U[op]['uh'][k] < 5:
                continue
            print('  %-22s %10d %10d' % (k, U[me]['uh'][k], U[op]['uh'][k]))
        for s in (me, op):
            uh = U[s]['uh']
            mv = sum(v for k, v in uh.items() if k.startswith('MOVE'))
            ac = sum(v for k, v in uh.items() if k.startswith('ACT'))
            ps = uh['PASS']
            tot = mv + ac + ps
            print('  %-5s 合计 %d 单位-小时: MOVE %d (%.1f%%) ACT %d (%.1f%%) PASS %d (%.1f%%)' % (
                L[s], tot, mv, 100.0 * mv / max(1, tot), ac, 100.0 * ac / max(1, tot), ps, 100.0 * ps / max(1, tot)))
        print('  每趟走路小时(均) / 趟数:')
        kinds = sorted({k for s in (0, 1) for k in U[s]['trips']},
                       key=lambda k: -sum(len(U[s]['trips'].get(k, [])) for s in (0, 1)))
        for k in kinds[:10]:
            row = []
            for s in (me, op):
                v = U[s]['trips'].get(k, [])
                row.append('%4d趟 %5.2fh' % (len(v), (sum(v) / len(v)) if v else 0))
            print('    %-20s %s' % (k, '  |  '.join(row)))
        for s in (me, op):
            n = sum(len(v) for v in U[s]['shed'].values())
            h = sum(sum(v) for v in U[s]['shed'].values())
            print('  %-5s 仓格落脚趟 %d (=%.1f/天), 走路 %d 单位-小时; 按目的: %s' % (
                L[s], n, n / 30.0, h,
                {k: len(v) for k, v in sorted(U[s]['shed'].items(), key=lambda x: -len(x[1]))[:6]}))

        # (e) 卖出时钟 + 价格路径
        print('\n-- (e) 卖出时钟 (小时直方图, 单位=件) --')
        for s in (me, op):
            hh, dd = sell_clock(R, H, s)
            print('  %s:' % L[s])
            for it in sorted(hh, key=lambda i: -sum(hh[i].values())):
                tot = sum(hh[it].values())
                top = sorted(hh[it].items(), key=lambda x: -x[1])[:5]
                print('    %-11s %5d件  峰值小时: %s' % (it, tot, ' '.join('h%d:%d' % x for x in top)))

        print('\n-- (e2) 市场价路径 (每日 h0 报价) 与逐日卖量 (OURS / THEM) --')
        h0 = {r['day']: r for r in H if r['hour'] == 0}
        _, dme = sell_clock(R, H, me)
        _, dop = sell_clock(R, H, op)
        contested = [it for it in core.ITEMS
                     if sum(dme[it].values()) + sum(dop[it].values()) > 30]
        print('  %-4s %s' % ('day', ' '.join('%-18s' % it[:9] for it in contested)))
        for d in range(0, 30):
            r = h0.get(d)
            if not r:
                continue
            cells = []
            for it in contested:
                cells.append('%4d %3d/%3d' % (r['px'][it], dme[it].get(d, 0), dop[it].get(d, 0)))
            print('  d%-3d %s' % (d, ' '.join('%-18s' % c for c in cells)))

        # (f) 开局
        print('\n-- (f) 开局现金 (前 5 天, 每 3 小时) OURS/THEM --')
        for d in range(5):
            cells = []
            for hh_ in range(0, 24, 3):
                r = next((x for x in H if x['day'] == d and x['hour'] == hh_), None)
                if r:
                    cells.append('%6.0f/%6.0f' % (r['money'][me], r['money'][op]))
            print('  d%d %s' % (d, ' '.join(cells)))
        print()


if __name__ == '__main__':
    main()
