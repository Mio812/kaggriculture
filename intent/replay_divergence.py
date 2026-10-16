# -*- coding: utf-8 -*-
# 单局分岔追踪(0914):两席动作相同的血统对局里, 逐步比较双方观测(钱/单位数/仓存/畜数/未喂/丢弃/被拒买单), 找出第一处状态分岔与后续连锁。
#   用法: python intent/replay_divergence.py <replay.json> [my_seat]
import sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
rp = sys.argv[1]; j = json.load(open(rp)); st = j['steps']; info = j.get('info') or {}; seed = int(info.get('seed'))
names = info.get('TeamNames') or ['?', '?']
my = int(sys.argv[2]) if len(sys.argv) > 2 else (1 if 'Mio' in str(names[1]) else 0)
print('info keys:', sorted(info.keys()))
for k in ('SubmissionIds', 'TeamIds', 'submission_ids', 'EpisodeId'):
    if k in info: print(' ', k, info[k])
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
tapes = []
for s in (0, 1):
    T = []
    for t in range(719):
        a = (st[t + 1][s].get('action') if t + 1 < len(st) else None) or PASS
        T.append({'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': [list(m) for m in (a.get('market') or [])]})
    tapes.append(T)
print('step 0 市场单: 席0 %s | 席1 %s' % (tapes[0][0]['market'], tapes[1][0]['market']))
print('step 0 农场: 席0 %s %s | 席1 %s %s' % (tapes[0][0]['farmer'], tapes[0][0]['hands'], tapes[1][0]['farmer'], tapes[1][0]['hands']))


def summar(o, s):
    f = o['farms'][s]; inv = (o.get('private') or {}).get('inventories') or []
    shed = f.get('shed') or {}
    shed_total = sum(int(v) for v in shed.values()) if isinstance(shed, dict) else -1
    an = collections.Counter(); unfed = 0
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict) and t.get('animal'):
                an[t['animal'][:2]] += 1
                if int(t.get('consecutive_unfed') or 0) >= 1: unfed += 1
    return {'money': f['money'], 'units': len(inv), 'shed': shed_total, 'wheat': int(shed.get('WHEAT', 0)) if isinstance(shed, dict) else -1,
            'anim': ' '.join('%s%d' % (k, v) for k, v in sorted(an.items())), 'unfed': unfed}


g = kagsim.Game(seed)
o0 = g.observe(0); print('观测 farm 键:', sorted(o0['farms'][0].keys())); print('private 键:', sorted((o0.get('private') or {}).keys()))
prev_tel = [None, None]; first_div = None
day_rows = []
for t in range(719):
    g.step(tapes[0][t], tapes[1][t])
    S = [summar(g.observe(s), s) for s in (0, 1)]
    tel = [g.telemetry(s) for s in (0, 1)]
    if t == 0: print('telemetry 键:', sorted(tel[0].keys()))
    ref = []
    for s in (0, 1):
        r = {k: v for k, v in tel[s].items() if k.startswith('refused') and v and (prev_tel[s] is None or v != prev_tel[s].get(k))}
        ref.append(r)
    prev_tel = tel
    key = lambda S1: (S1['units'], S1['anim'], S1['unfed'])
    if first_div is None and (key(S[0]) != key(S[1]) or abs(S[0]['money'] - S[1]['money']) > 60):
        first_div = t
        print('第一处非钱分岔/钱差>60: step %d d%d h%d 席0 %s 席1 %s' % (t, t // 24, t % 24, S[0], S[1]))
    if ref[0] or ref[1]:
        print('  step %3d d%2d h%2d 被拒: 席0 %s | 席1 %s | 钱 %.0f/%.0f 仓 %d/%d 单位 %d/%d' % (t, t // 24, t % 24, ref[0], ref[1], S[0]['money'], S[1]['money'], S[0]['shed'], S[1]['shed'], S[0]['units'], S[1]['units']))
    if t % 24 == 0 or t % 24 == 1 or t % 24 == 23:
        day_rows.append((t, S, {s: {'disc': tel[s].get('shed_discarded_units', 0), 'milk': tel[s]['produced_by_item'].get('MILK', 0), 'wool': tel[s]['produced_by_item'].get('WOOL', 0), 'fert': tel[s]['produced_by_item'].get('FERTILIZER', 0), 'straw': tel[s]['produced_by_item'].get('STRAWBERRY', 0)} for s in (0, 1)}))
print()
print('逐日(h0 / h1 / h23): step | 席0 钱 单位 仓 麦 畜 未喂 | 席1 同 | 累计丢弃/奶/毛/肥/莓 席0 | 席1')
for t, S, P in day_rows:
    print('%3d d%2d h%2d | %6.0f u%-2d 仓%3d 麦%3d %-14s 未喂%d | %6.0f u%-2d 仓%3d 麦%3d %-14s 未喂%d | %s | %s' % (
        t, t // 24, t % 24, S[0]['money'], S[0]['units'], S[0]['shed'], S[0]['wheat'], S[0]['anim'], S[0]['unfed'], S[1]['money'], S[1]['units'], S[1]['shed'], S[1]['wheat'], S[1]['anim'], S[1]['unfed'],
        '/'.join(str(P[0][k]) for k in ('disc', 'milk', 'wool', 'fert', 'straw')), '/'.join(str(P[1][k]) for k in ('disc', 'milk', 'wool', 'fert', 'straw'))))
# 动作首次分岔(农场动作)
for t in range(719):
    a0 = tapes[0][t]; a1 = tapes[1][t]
    if (a0['farmer'], a0['hands']) != (a1['farmer'], a1['hands']):
        print('农场动作首次分岔 step %d d%d h%d: 席0 %s %s | 席1 %s %s' % (t, t // 24, t % 24, a0['farmer'], a0['hands'], a1['farmer'], a1['hands'])); break
# 市场单差异 d6-d12
for t in range(144, 300):
    m0 = tapes[0][t]['market']; m1 = tapes[1][t]['market']
    if m0 != m1 and (m0 or m1):
        print('  市场单差 step %3d d%d h%2d | 席0 %s | 席1 %s' % (t, t // 24, t % 24, m0, m1))
