# -*- coding: utf-8 -*-
# 0928 USER「继续查, 空牧场的问题也要看」:逐日双方 牧场 / 鸡舍格数、动物数、空位、现金、工人、解锁地块、当日买入动物(BUY_ANIMAL 请求)。
#   用法: python intent/herd_capacity.py <sub>:<ep>[,<ep>] ...
import sys, json, collections

DAYS = (3, 6, 9, 12, 15, 18, 21, 24, 27)


def cap(ob, s):
    f = ob['farms'][s]
    past = coop = cow_sheep = geese = 0
    for row in f['tiles']:
        for x in row:
            if not isinstance(x, dict):
                continue
            k = x.get('kind')
            if k == 'PASTURE':
                past += 1
                if x.get('animal') in ('COW', 'SHEEP'):
                    cow_sheep += 1
            elif k == 'COOP':
                coop += 1
                if x.get('animal') == 'GOOSE':
                    geese += 1
    return past, coop, cow_sheep, geese, int(f['money']), 1 + len(f.get('hands') or []), len(f.get('unlocked_quadrants') or [])


for a in sys.argv[1:]:
    sub, eps = a.split(':')
    rows = {str(x['ep']): x for x in json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))}
    for ep in eps.split(','):
        J = json.load(open('/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, ep)))
        ST = J['steps']
        r = rows[ep]
        rw = [ST[-1][s].get('reward') for s in (0, 1)]
        me = 0 if abs((rw[0] or 0) - r['my_reward']) < 1 else 1
        op = 1 - me
        buys = {me: collections.Counter(), op: collections.Counter()}
        for t in range(1, len(ST)):
            for s in (me, op):
                for o in (ST[t][s].get('action') or {}).get('market') or []:
                    if o and o[0] == 'BUY_ANIMAL' and len(o) >= 3:
                        buys[s][((t - 1) // 24, o[1])] += int(o[2])
        print('==== 局 %s 对手 %s(%.0f)差 %+.0f' % (ep, r['opp_team'], r['opp_score'], r['my_reward'] - r['opp_reward']))
        print('     日 | 我方 牧场/鸡舍/牛羊/鹅/空牧场/空鸡舍/现金/工人/地块 | 对手 同')
        for d in DAYS:
            ob = ST[d * 24][0]['observation']
            A, B = cap(ob, me), cap(ob, op)
            fa = (A[0] - A[2], A[1] - A[3]); fb = (B[0] - B[2], B[1] - B[3])
            print('    d%-2d | 我 %2d/%d/%2d/%d 空 %d/%d $%6d 工 %2d 地 %d | 对手 %2d/%d/%2d/%d 空 %d/%d $%6d 工 %2d 地 %d' % (
                d, A[0], A[1], A[2], A[3], fa[0], fa[1], A[4], A[5], A[6], B[0], B[1], B[2], B[3], fb[0], fb[1], B[4], B[5], B[6]))
        for nm, s in (('我方', me), ('对手', op)):
            by = collections.defaultdict(list)
            for (d, k), n in sorted(buys[s].items()):
                by[d].append('%s×%d' % (k[:1], n))
            print('     %s 买动物请求(日: 种×数): %s' % (nm, {d: v for d, v in sorted(by.items())}))
