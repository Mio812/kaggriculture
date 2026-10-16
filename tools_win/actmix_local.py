# 本地动作构成 vs 对手 (固定店): 每局 各动作数 + 单位小时 (我 | 对), 按 6 天段的 走步/工作 与 仓库往返(PICKUP+DROP)
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1]; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        for si in range(720):
            d = si // 24; bk = 'd%02d' % (d // 6 * 6); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, A in (('me', A0 if seat == 0 else A1), ('op', A1 if seat == 0 else A0)):
                for ac in [A.get('farmer')] + list(A.get('hands') or []):
                    if not ac: continue
                    k_ = ac[0]; C[s]['uh'] += 1; C[s]['uh_' + bk] += 1
                    if k_ in MOVES: C[s]['move'] += 1; C[s]['move_' + bk] += 1
                    elif k_ == 'PASS': C[s]['pass'] += 1; C[s]['pass_' + bk] += 1
                    else:
                        C[s]['work'] += 1; C[s]['work_' + bk] += 1; C[s]['a_' + k_] += 1
                        if k_ in ('PICKUP', 'DROP'): C[s]['shed_' + bk] += 1
            g.step(A0, A1)
print('%s vs %s (%d 局) 每局均值 (我 | 对)' % (cand, opp, n))
print('  单位小时 %.0f|%.0f  走步 %.0f|%.0f  工作 %.0f|%.0f  空转 %.0f|%.0f  走步/工作 %.2f|%.2f' % (C['me']['uh'] / n, C['op']['uh'] / n, C['me']['move'] / n, C['op']['move'] / n, C['me']['work'] / n, C['op']['work'] / n, C['me']['pass'] / n, C['op']['pass'] / n, C['me']['move'] / max(1, C['me']['work']), C['op']['move'] / max(1, C['op']['work'])))
keys = sorted(set(k[2:] for s in C for k in C[s] if k.startswith('a_')))
print('  动作: ' + '  '.join('%s %.0f|%.0f' % (k[:6], C['me']['a_' + k] / n, C['op']['a_' + k] / n) for k in keys))
print('  按段 走步/工作 | 仓库往返/局: ' + '  '.join('%s %.2f|%.2f (%.0f|%.0f)' % (bk, C['me']['move_' + bk] / max(1, C['me']['work_' + bk]), C['op']['move_' + bk] / max(1, C['op']['work_' + bk]), C['me']['shed_' + bk] / n, C['op']['shed_' + bk] / n) for bk in ('d00', 'd06', 'd12', 'd18', 'd24')))
