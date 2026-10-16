# -*- coding: utf-8 -*-
# 0926 整体经济对比(USER「我们卡在分段应该是我们整体的原因」):
#   高段(评分 2400-2650)对中段(2200-2350)的真实天梯局(georgymamarin 全量库回放分片)+ h26 自己 2200+ 的天梯局(ladder_56554227 回放),
#   每局用 kagsim_tel2 按原种子/原店序重放双方真实动作(steps[t+1].action), 取整局经济账:
#   逐品类产量/卖出/收入、分类支出、买地步、每日雇工费、d9/d18/d25 畜群、收入分时段(d0-9/10-19/20-29)、终局钱。
#   用法: python intent/band_economy.py [最多局数=120]
import sys, os, json, csv, glob, collections, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
import pyarrow.parquet as pq
MAXN = int(sys.argv[1]) if len(sys.argv) > 1 else 120
GM = '/mnt/d/kaggle/data/gm_episodes/0926'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
def band(x): return 'hi' if 2400 <= x < 2650 else ('mid' if 2200 <= x < 2350 else None)
want = {}
for r in csv.DictReader(open(GM + '/episodes.csv', encoding='utf-8')):
    if r['type'] != 'EPISODE_TYPE_PUBLIC' or (r['end_time'] or '') < '2026-09-22': continue
    try: b0, b1 = band(float(r['rating_0'])), band(float(r['rating_1']))
    except Exception: continue
    if {b0, b1} == {'hi', 'mid'}: want[int(r['episode_id'])] = (0 if b0 == 'hi' else 1)
pf = pq.ParquetFile(GM + '/replays_2026-09f.parquet')
def profile(J, seat, g_tel_steps):
    return g_tel_steps
def analyze(J, seats):
    """seats: {'hi': s, 'mid': s} 或 {'us': s, 'op': s};返回每席位经济账"""
    ST = J['steps']; info = J.get('info') or {}
    seed = info.get('seed') or (J.get('configuration') or {}).get('seed')
    shops = ST[-1][0]['observation']['town']['unlocked_shops']
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed))
    land = {0: [], 1: []}; herd = {}; rev_win = {0: [0, 0, 0], 1: [0, 0, 0]}; prev_rev = {0: 0.0, 1: 0.0}; prev_land = {0: 0.0, 1: 0.0}; hires = {0: 0, 1: 0}
    for t in range(719):
        g.step(acts[0][t], acts[1][t])
        if t % 24 == 23 or t == 718:
            d = t // 24
            for s in (0, 1):
                tl = g.telemetry(s)
                if tl['spend_land'] > prev_land[s]: land[s].append(d); prev_land[s] = tl['spend_land']
                w = 0 if d < 10 else (1 if d < 20 else 2); rev_win[s][w] += tl['sell_revenue'] - prev_rev[s]; prev_rev[s] = tl['sell_revenue']
            if d in (9, 18, 25):
                f = g.observe(0)['farms']
                herd[d] = [collections.Counter(c.get('animal') for row in f[s]['tiles'] for c in row if isinstance(c, dict) and c.get('animal')) for s in (0, 1)]
    fin = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    out = {}
    for role, s in seats.items():
        tl = g.telemetry(s)
        out[role] = {'money': fin[s]['money'], 'won': fin[s]['money'] > fin[1 - s]['money'],
                     'rev': {it: tl['sell_rev_by_item'][it] for it in P}, 'prod': {it: tl['produced_by_item'][it] for it in P}, 'sold': {it: tl['sold_by_item'][it] for it in P},
                     'spend': {k: tl[k] for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid')},
                     'land': land[s], 'herd': {d: dict(herd[d][s]) for d in herd}, 'rev_win': rev_win[s], 'noop': sum(tl['unit_noop'].values())}
    return out
res = {'hi': [], 'mid': [], 'us': [], 'op': []}; n = 0
for gi in range(pf.metadata.num_row_groups):
    if n >= MAXN: break
    ids = pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist()
    if not any(i in want for i in ids): continue
    tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
    for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
        if eid not in want or n >= MAXN: continue
        try:
            J = json.loads(js); hs = want[eid]; o = analyze(J, {'hi': hs, 'mid': 1 - hs})
            res['hi'].append(o['hi']); res['mid'].append(o['mid']); n += 1
        except Exception as e:
            print('skip', eid, repr(e)[:80])
MY = {'Z-A', 'MioValentine'}
for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_56554227/1*.json')):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []
    mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: continue
    o = analyze(J, {'us': mine[0], 'op': 1 - mine[0]}); res['us'].append(o['us']); res['op'].append(o['op'])
print('高段对中段 %d 局(高段胜 %d)| h26 天梯 2200+ %d 局(胜 %d)' % (len(res['hi']), sum(x['won'] for x in res['hi']), len(res['us']), sum(x['won'] for x in res['us'])))
def med(L, f):
    xs = [f(x) for x in L]; xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else float('nan')
rows = [('终局钱', lambda x: x['money'])] + [('收入 ' + it, (lambda it: lambda x: x['rev'][it])(it)) for it in P] + \
       [('产量 ' + it, (lambda it: lambda x: x['prod'][it])(it)) for it in P if it != 'FERTILIZER'] + \
       [('支出 ' + k, (lambda k: lambda x: x['spend'][k])(k)) for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid')] + \
       [('买地块数', lambda x: len(x['land'])), ('第1块地日', lambda x: x['land'][0] if x['land'] else None), ('第2块地日', lambda x: x['land'][1] if len(x['land']) > 1 else None),
        ('第3块地日', lambda x: x['land'][2] if len(x['land']) > 2 else None), ('收入 d0-9', lambda x: x['rev_win'][0]), ('收入 d10-19', lambda x: x['rev_win'][1]), ('收入 d20-29', lambda x: x['rev_win'][2]),
        ('d18 牛', lambda x: x['herd'].get(18, {}).get('COW', 0)), ('d18 羊', lambda x: x['herd'].get(18, {}).get('SHEEP', 0)), ('d18 鹅', lambda x: x['herd'].get(18, {}).get('GOOSE', 0)), ('无效动作', lambda x: x['noop'])]
print('%-14s %10s %10s %10s %10s   (中位数)' % ('项', '高段', '中段', 'h26', 'h26对手'))
for nm, f in rows:
    print('%-14s %10.0f %10.0f %10.0f %10.0f' % (nm, med(res['hi'], f), med(res['mid'], f), med(res['us'], f), med(res['op'], f)))
buy4 = lambda L: sum(1 for x in L if len(x['land']) >= 3)
print('买齐第 4 块(3 次买地)的比例: 高段 %d/%d · 中段 %d/%d · h26 %d/%d · h26对手 %d/%d' % (buy4(res['hi']), len(res['hi']), buy4(res['mid']), len(res['mid']), buy4(res['us']), len(res['us']), buy4(res['op']), len(res['op'])))
