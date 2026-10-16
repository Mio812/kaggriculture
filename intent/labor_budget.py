# 全局优化的第一个对象 = 约束集本身: 整局单位工时的完整分配表(我方 vs 顶尖 52 席位)。
# 之前所有的邻域探针都在动某一格, 从来没有把【7,200 单位工时花在哪】这张表算出来。
# 口径: 1 个单位 1 小时 = 1 个动作(引擎每步每单位恰好一个 op)。总工时 = Σ_step n_units。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import teacher_run as TR

MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
DEV = '/home/mio/kaggriculture/dev'
KEYS = ['WATER', 'HARVEST', 'PLANT', 'CARE', 'FEED', 'COLLECT_FERTILIZER', 'FERTILIZE',
        'DIG', 'PICKUP', 'DROP', 'PLACE', 'BUILD_PASTURE', 'BUILD_COOP', 'MOVE', 'PASS']


def mix_from_replays(n=20):
    tot = collections.Counter()
    hours = 0
    yields = collections.Counter()
    for eid, seat, sc, dt in TR.teacher_list(2700)[:n]:
        d = json.load(open(TR.GOLD + '/%d.json' % eid))
        for st in d['steps']:
            cell = st[seat] if len(st) > seat else {}
            a = (cell or {}).get('action') or {}
            o = (cell or {}).get('observation') or {}
            ops = [a.get('farmer')] + list(a.get('hands') or [])
            for op in ops:
                if op:
                    tot['MOVE' if op[0] in MOVES else op[0]] += 1
                    hours += 1
            for mo in (a.get('market') or []):
                if mo and len(mo) > 2 and mo[0] == 'SELL' and isinstance(mo[1], str):
                    yields['sold'] += int(mo[2])
    return tot, hours / float(n), yields['sold'] / float(n)


def mix_from_sim(path, kn, tapes):
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import kagsim, grand_arena as GA
    tot = collections.Counter()
    hours = 0
    sold = 0
    for tp in tapes:
        os.environ['TAPE_FILE'] = tp
        a = GA.load_agent(path, 'c')
        for k, v in (kn or {}).items():
            a._P[k] = v
        b = GA.load_agent(DEV + '/tape_agent.py', 'o')
        g = kagsim.Game(int(json.load(open(tp))['seed']))
        for _ in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            act = a.agent(o0)
            for op in [act.get('farmer')] + list(act.get('hands') or []):
                if op:
                    tot['MOVE' if op[0] in MOVES else op[0]] += 1
                    hours += 1
            for mo in (act.get('market') or []):
                if mo and len(mo) > 2 and mo[0] == 'SELL' and isinstance(mo[1], str):
                    sold += int(mo[2])
            g.step(act, b.agent(o1))
    n = float(len(tapes))
    return tot, hours / n, sold / n


T, TH, TS = mix_from_replays(20)
tapes = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))[:12]
M, MH, MS = mix_from_sim(DEV + '/vN22a.py', {}, tapes)
nt = float(sum(T.values())) or 1.0
nm = float(sum(M.values())) or 1.0

print('=== 整局单位工时总预算 ===')
print('  顶尖 %.0f 工时/局   vN22a %.0f 工时/局   差 %+.0f (%.0f%%)' % (TH, MH, MH - TH, 100 * (MH / TH - 1)))
print('  顶尖卖 %.0f 件   vN22a 卖 %.0f 件   => 每 100 工时产出: 顶尖 %.2f 件 / 我方 %.2f 件'
      % (TS, MS, 100 * TS / TH, 100 * MS / MH))
print()
print('=== 工时分配表(绝对小时/局) ===')
print('%-20s %10s %10s %10s   %s' % ('动作', '顶尖', 'vN22a', '差', '读法'))
rows = []
for k in KEYS:
    t = T.get(k, 0) / 20.0 * (1.0)
    t = T.get(k, 0) / 20.0
    m = M.get(k, 0) / len(tapes)
    rows.append((k, t, m, m - t))
for k, t, m, d in sorted(rows, key=lambda r: -abs(r[3])):
    if t < 1 and m < 1:
        continue
    tag = ''
    if abs(d) >= 60:
        tag = '**我方多花 %.0f 小时**' % d if d > 0 else '**我方少花 %.0f 小时**' % (-d)
    print('%-20s %10.0f %10.0f %+10.0f   %s' % (k, t, m, d, tag))
print()
print('=== 生产性工时 vs 非生产性 ===')
PROD = ('WATER', 'HARVEST', 'PLANT', 'CARE', 'FEED', 'COLLECT_FERTILIZER', 'FERTILIZE', 'PLACE',
        'BUILD_PASTURE', 'BUILD_COOP')
tp_ = sum(T.get(k, 0) for k in PROD) / 20.0
mp_ = sum(M.get(k, 0) for k in PROD) / len(tapes)
print('  生产性: 顶尖 %.0f h (%.0f%%)  vN22a %.0f h (%.0f%%)   差 %+.0f h' % (tp_, 100 * tp_ / TH, mp_, 100 * mp_ / MH, mp_ - tp_))
print('  走路:   顶尖 %.0f h (%.0f%%)  vN22a %.0f h (%.0f%%)' % (T.get('MOVE', 0) / 20.0, 100 * T.get('MOVE', 0) / nt,
                                                                M.get('MOVE', 0) / len(tapes), 100 * M.get('MOVE', 0) / nm))
print('  空转:   顶尖 %.0f h (%.0f%%)  vN22a %.0f h (%.0f%%)' % (T.get('PASS', 0) / 20.0, 100 * T.get('PASS', 0) / nt,
                                                                M.get('PASS', 0) / len(tapes), 100 * M.get('PASS', 0) / nm))
print()
print('  => 每【生产性工时】产出: 顶尖 %.3f 件 / 我方 %.3f 件  (%.0f%%)'
      % (TS / tp_, MS / mp_, 100 * (MS / mp_) / (TS / tp_)))
