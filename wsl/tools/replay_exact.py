# 天梯回放的逐位本地重放 + 四把尺子: python replay_exact.py replay.json [--team MioValentine]
# 回放 info.seed + 双席动作流 → kagsim.Game(seed) 逐步重放(纯回放, 不修补) → 终钱与回放逐位核对 → telemetry / 产出审计 / 走步审计 / 差分成交台账
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kagsim
TEAM = 'MioValentine'
if '--team' in sys.argv: TEAM = sys.argv[sys.argv.index('--team') + 1]
JSON_DIR = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
path = [a for a in sys.argv[1:] if not a.startswith('--') and a != TEAM and a != JSON_DIR][0]
rep = json.load(open(path, encoding='utf-8'))
info = rep.get('info') or {}
seed = info.get('seed'); names = info.get('TeamNames'); names = eval(names) if isinstance(names, str) else (names or [])
me = names.index(TEAM) if TEAM in names else 0
opp = 1 - me
steps = rep['steps']
def act_of(si, seat):
    # Kaggle 回放: steps[t].action 是产生状态 t 的那步动作(在状态 t-1 上做出) ⇒ 状态 si 上的动作 = steps[si+1].action [实测 0903: 偏移 +1 才逐位一致]
    j = si + 1
    st = (steps[j][seat] if j < len(steps) and isinstance(steps[j][seat], dict) else {})
    a = st.get('action')
    return a if isinstance(a, dict) else {'farmer': ['PASS'], 'hands': [], 'market': []}
final_rep = [(steps[-1][0]['observation']['farms'][p]['money']) for p in (0, 1)]
g = kagsim.Game(int(seed))
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
ITEMS = ['STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'FERTILIZER', 'WHEAT', 'CARROT', 'TOMATO']
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}; INT = {'COW': 2, 'SHEEP': 3, 'GOOSE': 1}; FIRST = {'COW': 8, 'SHEEP': 6, 'GOOSE': 4}
acts = [collections.Counter(), collections.Counter()]; moves = [0, 0]; passes = [0, 0]
wheat = [[], []]; an = [collections.Counter(), collections.Counter()]
sold = [collections.Counter(), collections.Counter()]; sold_by4 = [collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)]
money_day = [[], []]; lost_night = [0, 0]
def units_io(act, o, night):
    invs = o['private']['inventories']; add = collections.Counter(); take = collections.Counter()
    for ui, ac in enumerate([act.get('farmer')] + list(act.get('hands', []))):
        if ui >= len(invs): continue
        if night or (ac and ac[0] == 'DROP'):
            for k, v in invs[ui].items(): add[k] += v
        if ac and ac[0] == 'PICKUP' and len(ac) >= 3: take[ac[1]] += int(ac[2])
    return add, take
for si in range(720):
    o = [g.observe(0), g.observe(1)]
    A = [act_of(si, 0), act_of(si, 1)]
    day, hour = si // 24, si % 24
    pre = []
    for p in (0, 1):
        f = o[p]['farms'][p]
        units = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
        for pos, ac in zip(units, [A[p].get('farmer')] + list(A[p].get('hands', []))):
            k = ac[0] if ac else 'PASS'
            if k in MOVES: moves[p] += 1
            elif k == 'PASS': passes[p] += 1
            else:
                acts[p][k] += 1
                if k == 'HARVEST':
                    t = f['tiles'][pos[1]][pos[0]]
                    if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'WHEAT': wheat[p].append(t.get('yield_units', 0))
        if hour == 23:
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict) and t.get('animal'):
                        sp = t['animal']; age = day + 1 - t.get('placed_day', day) - FIRST[sp]
                        if age >= 0 and age % INT[sp] == 0:
                            an[p]['产出夜'] += 1
                            if t.get('yield_units', 0) >= MAXH[sp]: an[p]['顶格丢'] += 1
                        if not t.get('fed_today'): an[p]['未喂'] += 1
                        if not t.get('cared_today'): an[p]['未照料'] += 1
                        an[p]['动物日'] += 1
        add, take = units_io(A[p], o[p], hour == 23)
        buys = collections.Counter()
        for m in A[p].get('market', []) or []:
            if m and m[0] == 'BUY_PRODUCT' and len(m) >= 3: buys[m[1]] += int(m[2])
        pre.append((dict(o[p]['private']['shed']), add, take, buys, sum(o[p]['private']['shed'].values()) + sum(sum(iv.values()) for iv in o[p]['private']['inventories'])))
    g.step(A[0], A[1])
    n = [g.observe(0), g.observe(1)]
    for p in (0, 1):
        after = n[p]['private']['shed']; before, add, take, buys, load = pre[p]
        for it in ITEMS:
            s = before.get(it, 0) + add.get(it, 0) + buys.get(it, 0) - take.get(it, 0) - after.get(it, 0)
            if s > 0: sold[p][it] += s; sold_by4[p][day // 4][it] += s
        if hour == 23:
            money_day[p].append(n[p]['farms'][p]['money'])
            lost_night[p] += max(0, load - sum(after.values()))
final_sim = [g.observe(p)['farms'][p]['money'] for p in (0, 1)]
exact = all(abs(final_sim[p] - final_rep[p]) < 0.5 for p in (0, 1))
print('== %s seed %s 席 %d=我(%s) vs %s | 终钱 回放 %s 重放 %s → %s' % (os.path.basename(path), seed, me, TEAM, names[opp] if len(names) > opp else '?', [round(x) for x in final_rep], [round(x) for x in final_sim], '逐位一致' if exact else '⚠️不一致(店/杂草 RNG 或版本差), 以下数字仅供参考'))
for p, tag in ((me, '我'), (opp, '对')):
    t = g.telemetry(p)
    print('%s: 卖 %d 件 $%.0f | 支出 $%.0f 雇工 $%.0f | 夜丢 %d(差分 %d) 死单 %d 拒买 %d | 动作 %d 走步 %d 空转 %d 每动作走 %.2f' % (
        tag, t['sold_units'], t['sell_revenue'], t['total_spend'], t['hire_paid'], t['shed_discarded_units'], lost_night[p], t['sell_dead_units'], t['refused_buy_product'] + t['refused_buy_seed'] + t['refused_buy_animal'], sum(acts[p].values()), moves[p], passes[p], moves[p] / max(1, sum(acts[p].values()))))
    print('   成交(差分): ' + '  '.join('%s %d' % (it[:5], sold[p][it]) for it in ITEMS if sold[p][it]))
    print('   动作: ' + '  '.join('%s %d' % (k[:6], v) for k, v in acts[p].most_common(10)))
    w = wheat[p]
    print('   麦收割 %d 次 均 %.2f 件 | 动物: %s' % (len(w), (sum(w) / len(w)) if w else 0, dict(an[p])))
    print('   钱(d3/6/9/12/15/18/21/24/27/29): ' + ' '.join('%.0f' % money_day[p][d] for d in (3, 6, 9, 12, 15, 18, 21, 24, 27, 29) if d < len(money_day[p])))
print('按 4 天段成交差(对−我): ' + ' | '.join('d%d-%d ' % (b * 4, b * 4 + 3) + ' '.join('%s%+d' % (it[:2], sold_by4[opp][b][it] - sold_by4[me][b][it]) for it in ITEMS if sold_by4[opp][b][it] - sold_by4[me][b][it]) for b in range(8)))
if JSON_DIR:
    os.makedirs(JSON_DIR, exist_ok=True)
    out = {'episode': os.path.basename(path).split('.')[0], 'seed': seed, 'me': me, 'opp_name': names[opp] if len(names) > opp else '', 'exact': exact,
           'final': {'me': final_rep[me], 'opp': final_rep[opp]}, 'seats': {}}
    for p, tag in ((me, 'me'), (opp, 'opp')):
        t = g.telemetry(p)
        out['seats'][tag] = {'telemetry': dict(t), 'sold': dict(sold[p]), 'sold_by4': {str(b): dict(sold_by4[p][b]) for b in range(8)}, 'acts': dict(acts[p]), 'moves': moves[p], 'passes': passes[p],
                             'wheat_harvests': len(wheat[p]), 'wheat_mean': (sum(wheat[p]) / len(wheat[p])) if wheat[p] else 0.0, 'animals': dict(an[p]), 'money_day': money_day[p], 'lost_night': lost_night[p]}
    json.dump(out, open(os.path.join(JSON_DIR, out['episode'] + '.json'), 'w'), ensure_ascii=False)
    print('json ->', os.path.join(JSON_DIR, out['episode'] + '.json'))
