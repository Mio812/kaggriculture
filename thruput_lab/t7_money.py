# T7: 配对钱尺. 候选(vN41a + 旋钮) 与 参照(vN22a) 在完全相同的 (对手, seed, 席位) 上各跑一局, 报差值.
# 尺子: (a) 同段磁带 ourband x2 席  (b) 公开件 x3 seed x2 席  (c) 天梯磁带 12 条 seat0  (d) 镜像 vs vN22a 24 城 x2 席(否决用)
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/thruput_lab'
OURBAND = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))
LADDER = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
PUBS = ['v_pk58.py', 'v48_agent.py', 'v_ik.py']
PUBSEEDS = [1510000, 1520000, 1530000]
MIRROR_SEEDS = [1600000 + 37 * i for i in range(24)]
LABEL = sys.argv[1]
KNOBS = json.loads(sys.argv[2])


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


def block(name, jobs):
    """jobs = [(opp_file, seed, seat, tape_or_None)]; 候选与参照各跑一遍."""
    rows = []
    for opp, seed, seat, tp in jobs:
        cm, co = play('vN41a.py', KNOBS, opp, seed, seat, tp)
        rm, ro = play('vN22a.py', {}, opp, seed, seat, tp)
        rows.append({'opp': os.path.basename(tp) if tp else opp, 'seed': seed, 'seat': seat,
                     'cand': cm, 'cand_opp': co, 'ref': rm, 'ref_opp': ro})
    d = [r['cand'] - r['ref'] for r in rows]
    cw = sum(1 for r in rows if r['cand'] > r['cand_opp'])
    rw = sum(1 for r in rows if r['ref'] > r['ref_opp'])
    se = st.stdev(d) / (len(d) ** 0.5) if len(d) > 1 else 0.0
    print('  %-12s n=%-3d  Δ钱 %+8.0f (SE %.0f)  候选胜 %d/%d  参照胜 %d/%d  候选均 %.0f 参照均 %.0f'
          % (name, len(rows), st.mean(d), se, cw, len(rows), rw, len(rows), st.mean(r['cand'] for r in rows), st.mean(r['ref'] for r in rows)), flush=True)
    return {'name': name, 'rows': rows, 'mean_d': st.mean(d), 'se': se, 'cand_w': cw, 'ref_w': rw, 'n': len(rows)}


print('== %s  KNOBS=%s ==' % (LABEL, KNOBS), flush=True)
res = {}
res['a_ourband'] = block('(a) 同段磁带', [('tape_agent.py', json.load(open(t))['seed'], s, t) for t in OURBAND for s in (0, 1)])
res['b_pubs'] = block('(b) 公开件', [(p, sd, s, None) for p in PUBS for sd in PUBSEEDS for s in (0, 1)])
res['c_ladder'] = block('(c) 天梯磁带', [('tape_agent.py', json.load(open(t))['seed'], 0, t) for t in LADDER])
res['d_mirror'] = block('(d) 镜像(否决)', [('vN22a.py', sd, s, None) for sd in MIRROR_SEEDS for s in (0, 1)])
json.dump(res, open(os.path.join(LAB, 'out_money_%s.json' % LABEL), 'w'))
