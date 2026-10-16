# -*- coding: utf-8 -*-
# 0926: 同底盘镜像解剖报告 —— 对手 = 裸底盘, 我方 = 同底盘 + 我方判断层 ⇒ 双方的一切系统差 = 我方自己那一层造成的。
#   读 knife_anatomy.py 记录(KAGSIM_TEL=kagsim_tel2, 带畜计数器):逐品类产量/卖量/收入差、分类支出差、畜出逃/封顶/加成丢失/肥未收、无效动作、劳动力分配(干活/走路/PASS)、逐日钱差;按 胜 / 负 / 平 分组。
#   用法: python intent/selfm_report.py <knife_dir>
import sys, os, json, glob, statistics as st, collections
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
R = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(sys.argv[1], 'knife_*.json')))]
print('局数 %d | 与闸门逐美元一致 %d' % (len(R), sum(1 for r in R if r.get('match'))))
def labor(acts, t0=144):
    c = collections.Counter()
    for a in acts[t0:]:
        for w in [a.get('farmer') or ['PASS']] + list(a.get('hands') or []):
            op = (w or ['PASS'])[0]
            c['move' if op in MOVES else ('pass' if op == 'PASS' else 'work')] += 1
            if op not in MOVES and op != 'PASS': c['op_' + op] += 1
    return c
def comp(r):
    me, op = r['me'], r['opp_seat']; T = r['daily'][-1]['tel']; a, b = T[me], T[op]
    d = {}
    for it in P:
        d['prod_' + it] = a['produced_by_item'].get(it, 0) - b['produced_by_item'].get(it, 0)
        d['sold_' + it] = a['sold_by_item'].get(it, 0) - b['sold_by_item'].get(it, 0)
        d['rev_' + it] = a['sell_rev_by_item'].get(it, 0) - b['sell_rev_by_item'].get(it, 0)
    for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid'): d[k] = -(a.get(k, 0) - b.get(k, 0))
    for k in ('animal_escaped', 'animal_cap_lost', 'animal_bonus_lost'):
        d[k] = sum((a.get(k) or {}).values()) - sum((b.get(k) or {}).values())
    d['fert_lost'] = a.get('fert_lost', 0) - b.get('fert_lost', 0)
    d['noop'] = sum(a['unit_noop'].values()) - sum(b['unit_noop'].values())
    A = r['acts']; la, lb = labor(A[str(me)] if isinstance(A, dict) else A[me]), labor(A[str(op)] if isinstance(A, dict) else A[op])
    for k in ('work', 'move', 'pass', 'op_WATER', 'op_HARVEST', 'op_PLANT', 'op_FEED', 'op_CARE', 'op_FERTILIZE'): d['lab_' + k] = la.get(k, 0) - lb.get(k, 0)
    d['margin'] = r['margin_me']
    return d
C = [(r, comp(r)) for r in R]
groups = {'胜': [c for r, c in C if c['margin'] > 0], '负': [c for r, c in C if c['margin'] < 0], '平': [c for r, c in C if c['margin'] == 0]}
print('胜 %d / 负 %d / 平 %d | 钱差中位 %+.0f' % (len(groups['胜']), len(groups['负']), len(groups['平']), st.median([c['margin'] for r, c in C])))
def row(k):
    out = []
    for g in ('胜', '负'):
        xs = [c[k] for c in groups[g]]; out.append(st.mean(xs) if xs else float('nan'))
    allx = [c[k] for r, c in C]
    return out + [st.mean(allx)]
print('\n%-22s %9s %9s %9s   (我方 − 裸底盘, 均值/局)' % ('项', '胜局', '负局', '全体'))
keys = (['rev_' + it for it in P] + ['spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid']
        + ['prod_' + it for it in P if it != 'FERTILIZER'] + ['animal_escaped', 'animal_cap_lost', 'animal_bonus_lost', 'fert_lost', 'noop']
        + ['lab_work', 'lab_move', 'lab_pass', 'lab_op_WATER', 'lab_op_HARVEST', 'lab_op_PLANT', 'lab_op_FEED', 'lab_op_CARE', 'lab_op_FERTILIZE', 'margin'])
for k in keys:
    w, l, a = row(k)
    if max(abs(w if w == w else 0), abs(l if l == l else 0), abs(a)) < 0.5: continue
    print('%-22s %9.1f %9.1f %9.1f' % (k, w, l, a))
# 逐日钱差(胜 / 负)
for g in ('胜', '负'):
    rs = [r for r, c in C if (c['margin'] > 0) == (g == '胜') and c['margin'] != 0]
    tr = []
    for dd in (6, 9, 12, 15, 18, 21, 24, 27, 29):
        xs = [r['daily'][dd]['money'][r['me']] - r['daily'][dd]['money'][r['opp_seat']] for r in rs if dd < len(r['daily'])]
        tr.append(st.mean(xs) if xs else float('nan'))
    print('逐日钱差 %s: ' % g + ' '.join('d%d %+.0f' % (dd, v) for dd, v in zip((6, 9, 12, 15, 18, 21, 24, 27, 29), tr)))
