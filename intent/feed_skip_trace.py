# -*- coding: utf-8 -*-
# 0925: 追踪底盘 R85「经济喂食」跳喂(FEED→PASS)与我方畜出逃的因果 —— 重打闸门里的一局(同种子/店序/席位), 给 ns['_r85_feed'] 套记录壳,
#   每晚 h23 找「今晚会逃」的畜(consecutive_unfed>=1 且今天没喂), 查它昨天是否被 R85 跳过、跳过时 _r86_next_feed 的预测、今天续带是否安排喂它。
#   用法: OPP=<对手包> python intent/feed_skip_trace.py <our_pkg> <idx> [<idx> ...]
import os, sys, json, random, itertools, importlib.util, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
OUR = sys.argv[1]; IDXS = [int(x) for x in sys.argv[2:]]; OPP = os.environ['OPP']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
rng = random.Random(int(os.environ.get('GRID_SEED', '924'))); jobs = []; idx = 0
for a, b in itertools.product(SHOPS, SHOPS):
    for k in range(2):
        shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '4000001')) + idx
        jobs.append((idx, seed, shops, idx % 2)); idx += 1
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
tot = collections.Counter()
for IDX in IDXS:
    _, seed, shops, opp_seat = jobs[IDX]; me = 1 - opp_seat
    A = load(OUR, 'ours_%d' % IDX); B = load(OPP, 'opp_%d' % IDX); mods = {me: A, opp_seat: B}
    skips = collections.defaultdict(list)            # day -> [(tile, animal, next_feed_pred)]
    patched = [False]
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); escapes = []
    for t in range(719):
        if not patched[0] and t >= 1:
            ns = (getattr(A, '_HY', None) or {}).get('ns')
            if ns and '_r85_feed' in ns:
                orig = ns['_r85_feed']; nf = ns['_r86_next_feed']
                def wrapped(obs, action, _orig=orig, _nf=nf, _ns=ns):
                    res = _orig(obs, action)
                    try:
                        if res is not action:
                            p = int(obs['player']); farm = obs['farms'][p]; pos = [farm['farmer'], *farm['hands']]
                            cmds0 = [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]
                            cmds1 = [res.get('farmer') or ['PASS'], *(res.get('hands') or [])]
                            for i, (c0, c1) in enumerate(zip(cmds0, cmds1)):
                                if c0 == ['FEED'] and c1 == ['PASS'] and i < len(pos):
                                    x, y = pos[i]; tile = farm['tiles'][y][x]
                                    skips[int(obs['step']) // 24].append(((x, y), tile.get('animal') if isinstance(tile, dict) else None, int(obs['step'])))
                    except Exception: pass
                    return res
                ns['_r85_feed'] = wrapped; patched[0] = True
        if t % 24 == 23 and t >= 144:
            o = g.observe(me); fm = o['farms'][me]
            for y, row in enumerate(fm['tiles']):
                for x, c in enumerate(row):
                    if isinstance(c, dict) and c.get('animal') and c.get('consecutive_unfed', 0) >= 1 and not c.get('fed_today'):
                        d = t // 24; prev = [s for s in skips.get(d - 1, []) if s[0] == (x, y)]
                        escapes.append((d, c['animal'], (x, y), bool(prev)))
        acts = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t
            acts[s] = mods[s].agent(o, None)
        g.step(acts[0], acts[1])
    fmm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    ns = (getattr(A, '_HY', None) or {}).get('ns') or {}
    rep = dict(ns.get('_R85_REPORT', {}))
    nsk = sum(len(v) for v in skips.values())
    esc_after_skip = sum(1 for e in escapes if e[3])
    tot['skips'] += nsk; tot['esc'] += len(escapes); tot['esc_after_skip'] += esc_after_skip
    tot['esc_sheep'] += sum(1 for e in escapes if e[1] == 'SHEEP'); tot['esc_sheep_after_skip'] += sum(1 for e in escapes if e[1] == 'SHEEP' and e[3])
    print('局 %d 种子 %d 我方席 %d | 钱差 %+.0f | R85 跳喂 %d 次(报告 feed_skips=%s)| 我方出逃 %d, 其中前一天被 R85 跳喂 %d | 出逃: %s' % (
        IDX, seed, me, fmm[me]['money'] - fmm[opp_seat]['money'], nsk, rep.get('feed_skips'), len(escapes), esc_after_skip,
        [(d, a[:2], xy, 'R85' if s else '-') for d, a, xy, s in escapes][:14]), flush=True)
print('合计:', dict(tot))
