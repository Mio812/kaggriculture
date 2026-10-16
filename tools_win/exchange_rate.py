# 兑换率测试(第三次被要求, 现在做): 在确定性对局里, 挑「我方单位在走路/PASS 而其所站格上有合法生产动作」的时刻,
# 把该单位这一小时的动作换成那个生产动作, 精确 rollout 到终局, 记 Δ终局钱(我方)与 Δ钱差。输出按边际价值排序的分布。
import os, sys, json, glob, random, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; ME = os.environ.get('XR_ME', 'vN22a.py'); N_PER_KIND = int(os.environ.get('XR_N', '8'))
tape = sys.argv[1]; os.environ['TAPE_FILE'] = tape; seed = json.load(open(tape))['seed']
SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}; MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST', 'PASS'}
GOODS = ('MILK', 'WOOL', 'EGG', 'STRAWBERRY', 'MELON', 'TOMATO')
def run(inject=None, record=False, probe_t=None):
    a = GA.load_agent(os.path.join(DEV, ME), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    rec = []; probe = None
    for t in range(719):
        o0 = g.observe(0); A = a.agent(o0); B = b.agent(g.observe(1))
        if probe_t is not None and t == probe_t: probe = o0
        if inject and inject[0] == t:
            ops = [A['farmer']] + list(A['hands']); ops[inject[1]] = inject[2]; A = {'farmer': ops[0], 'hands': ops[1:], 'market': A['market']}
        if record: rec.append((o0, A))
        g.step(A, B)
    f = g.observe(0)['farms']; return f[0]['money'], f[1]['money'], rec, probe
bm, bo, rec, _ = run(record=True)
seen = {}
for o0, A in rec:
    for op in [A['farmer']] + list(A['hands']):
        if op and op[0] not in seen: seen[op[0]] = list(op)
plant_fmt = seen.get('PLANT', ['PLANT', 'WHEAT'])
cands = []
for t, (o0, A) in enumerate(rec):
    me = o0['farms'][0]; units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]; ops = [A['farmer']] + list(A['hands'])
    invs = (o0.get('private') or {}).get('inventories') or []; seeds = (o0.get('private') or {}).get('seeds') or {}
    for ui, (u, op) in enumerate(zip(units, ops)):
        if not op or op[0] not in MOVES: continue
        x, y = u; tile = me['tiles'][y][x]; inv = invs[ui] if ui < len(invs) else {}
        if tile is None:
            if (x, y) not in SHED:
                for crop, n in seeds.items():
                    if n > 0: cands.append((t, ui, [plant_fmt[0], crop] + list(plant_fmt[2:]), 'PLANT_' + crop, (x, y))); break
            elif any(inv.get(k, 0) > 0 for k in GOODS): cands.append((t, ui, ['DROP'], 'DROP', (x, y)))
            continue
        if not isinstance(tile, dict): continue   # 'LOCKED' 等字符串格
        k = tile.get('kind')
        if k == 'PLANT':
            if not tile.get('watered_today'): cands.append((t, ui, ['WATER'], 'WATER', (x, y)))
            if tile.get('fertilized_until_day', -1) < o0['day'] and inv.get('FERTILIZER', 0) > 0: cands.append((t, ui, ['FERTILIZE'], 'FERTILIZE', (x, y)))
            if tile.get('yield_units', 0) >= 1: cands.append((t, ui, ['HARVEST'], 'HARVEST', (x, y)))
        elif k in ('PASTURE', 'COOP') and tile.get('animal'):
            if not tile.get('fed_today') and inv.get('WHEAT', 0) > 0: cands.append((t, ui, ['FEED'], 'FEED', (x, y)))
            if not tile.get('cared_today'): cands.append((t, ui, ['CARE'], 'CARE', (x, y)))
            if tile.get('fertilizer_available'): cands.append((t, ui, ['COLLECT_FERTILIZER'], 'COLLECT_FERTILIZER', (x, y)))
        elif k == 'WEED': cands.append((t, ui, ['DIG'], 'DIG', (x, y)))
random.seed(7)
by_kind = {}
for c in cands: by_kind.setdefault(c[3].split('_')[0] if c[3].startswith('PLANT') else c[3], []).append(c)
sample = []
for kind, L in by_kind.items(): sample += random.sample(L, min(N_PER_KIND, len(L)))
print('tape %s seed %d  基线 我 %.0f 对 %.0f | 候选时刻 %d(走路/PASS 且站格有合法生产动作), 抽 %d' % (os.path.basename(tape), seed, bm, bo, len(cands), len(sample)))
print('  候选按类: ' + ', '.join('%s %d' % (k, len(v)) for k, v in sorted(by_kind.items())))
rows = []
for t, ui, op, kind, xy in sample:
    m, o, _, pr = run(inject=(t, ui, op), probe_t=t + 1)
    # 生效检查: 注入后一小时该格/背包状态是否与基线不同
    base_next = rec[t + 1][0] if t + 1 < len(rec) else None; eff = None
    if base_next is not None and pr is not None:
        x, y = xy; eff = json.dumps(base_next['farms'][0]['tiles'][y][x], sort_keys=True) != json.dumps(pr['farms'][0]['tiles'][y][x], sort_keys=True) or json.dumps((base_next.get('private') or {}).get('inventories'), sort_keys=True) != json.dumps((pr.get('private') or {}).get('inventories'), sort_keys=True)
    rows.append((m - bm, (m - o) - (bm - bo), kind, t // 24, t % 24, ui, xy, eff))
rows.sort(key=lambda r: -r[0])
print('%9s %9s %-19s %4s %3s %3s %-8s %s' % ('Δ我方钱', 'Δ钱差', '动作', 'day', 'h', 'u', 'tile', '生效'))
for r in rows: print('%+9.0f %+9.0f %-19s %4d %3d %3d %-8s %s' % (r[0], r[1], r[2], r[3], r[4], r[5], str(r[6]), r[7]))
eff_rows = [r for r in rows if r[7]]
d = [r[0] for r in eff_rows]; dd = [r[1] for r in eff_rows]
if d:
    d_sorted = sorted(d, reverse=True); top = max(1, len(d) // 5)
    print('生效 %d/%d: Δ我方钱 均 %+.0f 中位 %+.0f | Δ钱差 均 %+.0f 中位 %+.0f | 前 20%% 动作占正值总和 %.0f%%' % (len(eff_rows), len(rows), st.mean(d), st.median(d), st.mean(dd), st.median(dd), 100 * sum(x for x in d_sorted[:top] if x > 0) / max(1, sum(x for x in d if x > 0))))
    for kind in sorted(set(r[2] for r in eff_rows)):
        ks = [r[0] for r in eff_rows if r[2] == kind]; print('   %-19s n=%2d 均 %+7.0f 中位 %+7.0f max %+7.0f min %+7.0f' % (kind, len(ks), st.mean(ks), st.median(ks), max(ks), min(ks)))
