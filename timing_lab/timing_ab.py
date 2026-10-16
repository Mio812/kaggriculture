# 背包侧卖出择时 A/B: vN26a(hold_sell) vs 父版本 vN22a, 四把尺子.
#   R1A = 12 条天梯录带(ladder_opp_tapes), 席 0
#   R1B = 22 条未见录带(ladder_opp_tapes_new), 席 0
#   R2  = 反应式公开对手 v_pk58 / v48_agent / v_ik, 1510000-1530000, 双席
#   R3  = 镜像 vs vN22a 本尊, 48 局(否决闸)
# 用法: python timing_ab.py R1A|R1B|R2|R3 [detail]
import os, sys, json, glob, statistics as st, multiprocessing as mp, collections

DEV = '/home/mio/kaggriculture/dev'
CAND = 'vN26a.py'
PARENT = 'vN22a.py'
HELD = ('STRAWBERRY', 'TOMATO', 'EGG')
ITEMS = ('WHEAT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
VARIANTS = [
    ('parent', PARENT, {}),
    ('V1 straw17+tom21+egg21', CAND, {'hold_sell': 'STRAWBERRY:17,TOMATO:21,EGG:21'}),
    ('V2 tom21+egg21', CAND, {'hold_sell': 'TOMATO:21,EGG:21'}),
    ('V3 straw17', CAND, {'hold_sell': 'STRAWBERRY:17'}),
    ('V1m0 no drop-suppress', CAND, {'hold_sell': 'STRAWBERRY:17,TOMATO:21,EGG:21', 'hold_drop_mode': 0}),
    ('V1k4 hold_k=4', CAND, {'hold_sell': 'STRAWBERRY:17,TOMATO:21,EGG:21', 'hold_k': 4.0}),
]


def _play(args):
    ag, knobs, opp, seed, seat, tape, detail = args
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import kagsim, grand_arena as GA
    if tape: os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, ag), 'c')
    if knobs: a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, opp), 'o')
    g = kagsim.Game(seed)
    sold_h = collections.defaultdict(collections.Counter)   # item -> hour -> units
    place_h = collections.defaultdict(collections.Counter)  # item -> hour -> units placed
    moves = 0; drops = 0; places = 0; passes = 0; acts = 0
    prev = dict(g.telemetry(seat)['sold_by_item']) if detail else None
    import time as _t
    tsum = 0.0; tmax = 0.0; tn = 0
    for _ in range(719):
        ob = g.observe(seat)
        t0 = _t.perf_counter(); A = a.agent(ob); t1 = _t.perf_counter()
        tsum += t1 - t0; tmax = max(tmax, t1 - t0); tn += 1
        if detail:
            h = ob['hour']
            for o in [A['farmer']] + list(A['hands']):
                if not o: continue
                acts += 1
                if o[0] in ('NORTH', 'SOUTH', 'EAST', 'WEST'): moves += 1
                elif o[0] == 'DROP': drops += 1
                elif o[0] == 'PLACE':
                    places += 1
                    if len(o) >= 3: place_h[o[1]][h] += int(o[2])
                elif o[0] == 'PASS': passes += 1
        B = b.agent(g.observe(1 - seat))
        if seat == 0: g.step(A, B)
        else: g.step(B, A)
        if detail:
            cur = g.telemetry(seat)['sold_by_item']
            for k, v in cur.items():
                d = v - prev.get(k, 0)
                if d: sold_h[k][h] += d
            prev = dict(cur)
    f = g.observe(seat)['farms']
    tel = g.telemetry(seat); telo = g.telemetry(1 - seat)
    return {'me': f[seat]['money'], 'opp': f[1 - seat]['money'],
            'osold': dict(telo['sold_by_item']), 'orev': telo['sell_revenue'], 'rev': tel['sell_revenue'],
            'sold': dict(tel['sold_by_item']), 'disc': dict(tel['discarded_by_item']),
            'shed_disc': tel['shed_discarded_units'], 'sell_dead': tel['sell_dead_units'],
            'sold_h': {k: dict(v) for k, v in sold_h.items()}, 'place_h': {k: dict(v) for k, v in place_h.items()},
            'moves': moves, 'drops': drops, 'places': places, 'passes': passes, 'acts': acts,
            'tms': 1000.0 * tsum / max(1, tn), 'tmax': 1000.0 * tmax}


def jobs_for(mode):
    if mode == 'R1A':
        tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
        return [(tp, json.load(open(tp))['seed'], 'tape_agent.py', 0) for tp in tapes], True
    if mode == 'R1B':
        tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new/*.json'))
        return [(tp, json.load(open(tp))['seed'], 'tape_agent.py', 0) for tp in tapes], True
    if mode == 'R2':
        seeds = [b + i * 37 for b in (1510000, 1520000, 1530000) for i in range(6)]
        return [(None, sd, op, se) for op in ('v_pk58.py', 'v48_agent.py', 'v_ik.py') for sd in seeds for se in (0, 1)], False
    if mode == 'R3':
        seeds = [b + i * 37 for b in (1510000, 1520000, 1530000, 1540000, 1550000, 1560000) for i in range(4)]
        return [(None, sd, PARENT, se) for sd in seeds for se in (0, 1)], False
    raise SystemExit('bad mode')


def main():
    mode = sys.argv[1]
    detail_flag = 'detail' in sys.argv[2:]
    cells, det_default = jobs_for(mode)
    detail = det_default or detail_flag
    base = VARIANTS if mode != 'R3' else [VARIANTS[0]] + VARIANTS[1:]
    sel = os.environ.get('ARMS')
    if sel: arms = [VARIANTS[int(i)] for i in sel.split(',')]
    else: arms = base[:4]
    out_path = '/mnt/d/kaggle/kaggriculture/timing_lab/out_%s.json' % mode
    R = json.load(open(out_path)) if os.path.exists(out_path) else {}
    jobs = []
    for name, ag, kn in arms:
        for tp, sd, op, se in cells:
            jobs.append((ag, kn, op, sd, se, tp, detail))
    print('%s: %d arms x %d cells = %d games, detail=%s (arms=%s)' % (mode, len(arms), len(cells), len(jobs), detail, [n for n, _, _ in arms]))
    sys.stdout.flush()
    with mp.Pool(4) as pool:
        out = pool.map(_play, jobs, chunksize=1)
    for j, r in zip(jobs, out):
        R.setdefault(j[1] and json.dumps(j[1], sort_keys=True) or '{}', {})[str((j[2], j[3], j[4], j[5]))] = r
    shown = [v for v in VARIANTS if (json.dumps(v[2], sort_keys=True) if v[2] else '{}') in R]
    if mode == 'R3': shown = [v for v in shown if v[2]]
    keys = [(n, json.dumps(k, sort_keys=True) if k else '{}') for n, a, k in shown]
    par_key = keys[0][1] if (mode != 'R3' and keys and keys[0][1] == '{}') else None
    cellk = [str((op, sd, se, tp)) for tp, sd, op, se in cells]
    json.dump(R, open(out_path, 'w'))

    print('\n%-26s %9s %9s %10s | %14s %8s %6s' % ('变体', '我方均钱', '对手均钱', 'Δ钱差', 'Δ钱差 vs 父', '配对正', '胜'))
    stash = {}
    for name, k in keys:
        r = [R[k][c] for c in cellk]
        d = [x['me'] - x['opp'] for x in r]
        line_extra = ''
        if par_key is not None and k != par_key:
            dp = [R[par_key][c]['me'] - R[par_key][c]['opp'] for c in cellk]
            dd = [u - v for u, v in zip(d, dp)]
            se_ = st.stdev(dd) / len(dd) ** 0.5 if len(dd) > 1 else 0.0
            line_extra = '%+8.0f±%-5.0f %3d/%2d' % (st.mean(dd), se_, sum(1 for x in dd if x > 0), len(dd))
            mp_ = st.mean(x['me'] for x in r) - st.mean(R[par_key][c]['me'] for c in cellk)
            op_ = st.mean(x['opp'] for x in r) - st.mean(R[par_key][c]['opp'] for c in cellk)
            stash[name] = (dd, mp_, op_)
        print('%-26s %9.0f %9.0f %10.0f | %22s %3d/%2d' % (
            name, st.mean(x['me'] for x in r), st.mean(x['opp'] for x in r), st.mean(d),
            line_extra, sum(1 for x in d if x > 0), len(d)))
    for name, (dd, mp_, op_) in stash.items():
        print('   %-24s 我方Δ钱 %+8.0f   对手Δ钱 %+8.0f' % (name, mp_, op_))

    print('\n-- 卖出件数 / 丢弃 / 物流 (每局均值) --')
    print('%-26s %s %8s %8s %9s %8s %8s %8s' % ('变体', ' '.join('%9s' % i for i in ITEMS), '总卖', '仓丢弃', '卖单落空', '走步', 'DROP', 'PLACE'))
    for name, k in keys:
        r = [R[k][c] for c in cellk]
        print('%-26s %s %8.0f %8.1f %9.1f %8.0f %8.1f %8.1f' % (
            name, ' '.join('%9.1f' % st.mean(x['sold'].get(i, 0) for x in r) for i in ITEMS),
            st.mean(sum(x['sold'].values()) for x in r), st.mean(x['shed_disc'] for x in r),
            st.mean(x['sell_dead'] for x in r), st.mean(x['moves'] for x in r),
            st.mean(x['drops'] for x in r), st.mean(x['places'] for x in r)))
    print('\n-- 对手卖出件数 (每局均值) + 双方卖出总收入 --')
    print('%-26s %s %10s %10s' % ('变体', ' '.join('%9s' % i for i in ITEMS), '我方收入', '对手收入'))
    for name, k in keys:
        r = [R[k][c] for c in cellk]
        if any('osold' not in x for x in r): print('%-26s (旧结果无对手遥测)' % name); continue
        print('%-26s %s %10.0f %10.0f' % (name, ' '.join('%9.1f' % st.mean(x['osold'].get(i, 0) for x in r) for i in ITEMS),
                                          st.mean(x['rev'] for x in r), st.mean(x['orev'] for x in r)))
    print('\n-- agent() 耗时 ms (机器同时有 17 个搜索进程, 计时偏高) --')
    for name, k in keys:
        r = [R[k][c] for c in cellk]
        print('   %-24s mean=%.2f  max=%.2f' % (name, st.mean(x['tms'] for x in r), max(x['tmax'] for x in r)))

    if detail:
        print('\n-- 延卖品成交小时直方图 (件/局) --')
        for name, k in keys:
            r = [R[k][c] for c in cellk]
            print('  %s' % name)
            for it in HELD:
                row = [sum(x['sold_h'].get(it, {}).get(str(h), x['sold_h'].get(it, {}).get(h, 0)) for x in r) / len(r) for h in range(24)]
                print('    %-11s tot=%6.1f  ' % (it, sum(row)) + ' '.join('h%d:%.0f' % (h, v) for h, v in enumerate(row) if v >= 0.5))
            for it in HELD:
                row = [sum(x['place_h'].get(it, {}).get(str(h), x['place_h'].get(it, {}).get(h, 0)) for x in r) / len(r) for h in range(24)]
                if sum(row) > 0:
                    print('    PLACE %-5s tot=%6.1f  ' % (it, sum(row)) + ' '.join('h%d:%.0f' % (h, v) for h, v in enumerate(row) if v >= 0.5))
    json.dump(R, open(out_path, 'w'))
    print('\nsaved %s' % out_path)


if __name__ == '__main__':
    main()
