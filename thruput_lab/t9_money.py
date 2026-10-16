# T9: 高 n 配对钱尺. 用法: t9_money.py <标签> <agent文件> <knobs_json> [blocks=amp]
#   a = 同段磁带 4 条 x 2 席   m = 镜像 vs vN22a 48 城 x 2 席   p = 公开件 3 个 x 6 seed x 2 席
# 统计口径: 磁带/公开件 = 配对差 Δ(我方钱) 与 Δ(净胜 = 我方 − 对手); 镜像 = 直接对打的净胜(方差最小).
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/thruput_lab'
OURBAND = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))
PUBS = ['v_pk58.py', 'v48_agent.py', 'v_ik.py']
PUBSEEDS = [1510000, 1520000, 1530000, 1540000, 1550000, 1560000]
MIRROR_SEEDS = [1600000 + 37 * i for i in range(48)]
LABEL, AGENT, KNOBS = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
BLOCKS = sys.argv[4] if len(sys.argv) > 4 else 'amp'


def play(me_file, me_knobs, opp_file, seed, seat, tape=None):
    if tape: os.environ['TAPE_FILE'] = tape
    a = GA.load_agent(os.path.join(DEV, me_file), 'c')
    if me_knobs: a._P.update(me_knobs)
    b = GA.load_agent(os.path.join(DEV, opp_file), 'o')
    g = kagsim.Game(seed)
    for _ in range(719):
        if seat == 0: g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else: g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    o = g.observe(seat)
    return o['farms'][seat]['money'], o['farms'][1 - seat]['money']


def stat(v):
    return st.mean(v), (st.stdev(v) / (len(v) ** 0.5) if len(v) > 1 else 0.0)


def paired(name, jobs):
    """候选与参照 vN22a 各打同一个固定对手, 报配对差."""
    dm, dg, cw, rw = [], [], 0, 0
    cs, rs = [], []
    for opp, seed, seat, tp in jobs:
        cm, co = play(AGENT, KNOBS, opp, seed, seat, tp)
        rm, ro = play('vN22a.py', {}, opp, seed, seat, tp)
        dm.append(cm - rm); dg.append((cm - co) - (rm - ro))
        cw += cm > co; rw += rm > ro; cs.append(cm); rs.append(rm)
    m1, s1 = stat(dm); m2, s2 = stat(dg)
    print('  %-14s n=%-3d Δ我方钱 %+8.0f (SE %6.0f, %.1fSE) | Δ净胜 %+8.0f (SE %6.0f, %.1fSE) | 胜 候选 %d 参照 %d | 均 %.0f vs %.0f'
          % (name, len(dm), m1, s1, abs(m1) / max(1e-9, s1), m2, s2, abs(m2) / max(1e-9, s2), cw, rw, st.mean(cs), st.mean(rs)), flush=True)
    return {'n': len(dm), 'd_money': m1, 'se_money': s1, 'd_margin': m2, 'se_margin': s2, 'cand_w': cw, 'ref_w': rw}


def mirror(name, seeds):
    """候选直接打 vN22a; 同时给 vN22a 自战当席位基线."""
    cg, bg, cw, bw = [], [], 0, 0
    for sd in seeds:
        for seat in (0, 1):
            cm, co = play(AGENT, KNOBS, 'vN22a.py', sd, seat)
            rm, ro = play('vN22a.py', {}, 'vN22a.py', sd, seat)
            cg.append(cm - co); bg.append(rm - ro); cw += cm > co; bw += rm > ro
    m1, s1 = stat(cg); m2, s2 = stat(bg)
    n = len(cg)
    print('  %-14s n=%-3d 净胜 %+8.0f (SE %6.0f, %.1fSE) 胜 %d/%d (%.1f%%) | vN22a 自战基线 净胜 %+.0f 胜 %d/%d'
          % (name, n, m1, s1, abs(m1) / max(1e-9, s1), cw, n, 100.0 * cw / n, m2, bw, n), flush=True)
    return {'n': n, 'margin': m1, 'se': s1, 'wins': cw, 'base_margin': m2, 'base_wins': bw}


print('== %s  agent=%s KNOBS=%s ==' % (LABEL, AGENT, KNOBS), flush=True)
res = {}
if 'a' in BLOCKS:
    res['ourband'] = paired('(a) 同段磁带', [('tape_agent.py', json.load(open(t))['seed'], s, t) for t in OURBAND for s in (0, 1)])
if 'm' in BLOCKS:
    res['mirror'] = mirror('(m) 镜像48x2', MIRROR_SEEDS)
if 'p' in BLOCKS:
    res['pubs'] = paired('(p) 公开件6seed', [(p, sd, s, None) for p in PUBS for sd in PUBSEEDS for s in (0, 1)])
json.dump(res, open(os.path.join(LAB, 'out_t9_%s.json' % LABEL), 'w'))
print('DONE %s' % LABEL, flush=True)
