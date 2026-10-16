# -*- coding: utf-8 -*-
# 从某位顶尖玩家的所有回放(日包)提取逐日策略中位数 → 计划目标表(plan_targets 同格式) + 风格判定(固定路线 / 反应式)。
# 用法: python intent/player_plan.py <队名子串> <out targets json> [max_games]
import os, sys, re, glob, json, hashlib, collections, statistics
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import strategy_ledger as SL, tape_states as TS
name, out = sys.argv[1], sys.argv[2]
MAXG = int(sys.argv[3]) if len(sys.argv) > 3 else 400
pat = re.compile(r'"TeamNames": \[([^\]]*)\]')
files = []
for f in sorted(glob.glob('/mnt/d/kaggle/data/daily/*.json')):
    with open(f, 'rb') as fh:
        head = fh.read(6000).decode('utf-8', 'ignore')
    m = pat.search(head)
    if m and name in m.group(1):
        files.append(f)
files = files[-MAXG:]


def ops(a):
    return '|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ([a.get('farmer') or ['PASS']] + list(a.get('hands') or [])))


def ph(tape, n):
    h = hashlib.md5()
    for a in tape[:n]:
        h.update(ops(a).encode()); h.update(b';')
    return h.hexdigest()[:8]


rows = []; hashes = collections.defaultdict(collections.Counter); states = collections.defaultdict(collections.Counter)
for f in files:
    j = json.load(open(f)); st = j['steps']; names = j['info'].get('TeamNames') or []
    seats = [i for i, n in enumerate(names) if n and name in n]
    if not seats:
        continue
    seat = seats[0]
    tape = [{'farmer': (st[i + 1][seat].get('action') or {}).get('farmer') or ['PASS'], 'hands': list((st[i + 1][seat].get('action') or {}).get('hands') or [])} for i in range(360)]
    for n in (24, 144, 360):
        hashes[n][ph(tape, n)] += 1
    states[144][TS.farm_state(st[144][seat]['observation'], seat)['tiles_nw']] += 1
    r = [x for x in SL.one(f) if x['seat'] == seat]
    if r:
        rows.append(r[0])
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO'); ANIMALS = ('COW', 'SHEEP', 'GOOSE'); P = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')
days = []
for d in range(30):
    rs = [r['days'][d] for r in rows if r['days'][d]['s']]
    med = lambda f: statistics.median([f(x) for x in rs]) if rs else None
    days.append({'crops': {c: med(lambda x, i=i: x['s']['crops'][i]) for i, c in enumerate(CROPS)}, 'animals': {a: med(lambda x, i=i: x['s']['animals'][i]) for i, a in enumerate(ANIMALS)},
                 'quads': med(lambda x: x['s']['quads']), 'money': med(lambda x: x['s']['money']), 'hires': med(lambda x: x['hires']),
                 'sell': {p: med(lambda x, i=i: x['sell'][i]) for i, p in enumerate(P)}, 'buy_feed': med(lambda x: x['buy_feed']), 'buy_fert': med(lambda x: x['buy_fert'])})
style = 'fixed-route' if len(hashes[144]) <= max(2, len(files) // 10) else 'reactive'
json.dump({name: {'n': len(rows), 'won': sum(r['won'] for r in rows) / max(1, len(rows)), 'bank_med': statistics.median([r['bank'] for r in rows]) if rows else None, 'days': days,
                  'style': style, 'prefix_distinct': {str(k): len(v) for k, v in hashes.items()}, 'state144_distinct': len(states[144])}}, open(out, 'w'), ensure_ascii=False)
print('%-20s games %3d won %3.0f%% bank %6.0f | prefix distinct @24/144/360 = %d/%d/%d, state144 distinct %d ⇒ %s' % (name, len(rows), 100 * sum(r['won'] for r in rows) / max(1, len(rows)), statistics.median([r['bank'] for r in rows]) if rows else 0, len(hashes[24]), len(hashes[144]), len(hashes[360]), len(states[144]), style))
