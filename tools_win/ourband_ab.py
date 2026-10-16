# 同段位 4 对手 × 双席 × 配对 vs vN22a: 用 _P 覆盖测候选。用法: ourband_ab.py cand1.json [cand2.json ...]
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband/*.json'))
def play(knobs, tp, seat):
    os.environ['TAPE_FILE'] = tp; seed = json.load(open(tp))['seed']
    a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'c'); a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        g.step(a.agent(o0), b.agent(o1)) if seat == 0 else g.step(b.agent(o0), a.agent(o1))
    f = g.observe(0)['farms']; return (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
base = [play({}, tp, s) for tp in TAPES for s in (0, 1)]
bd = [m - o for m, o in base]
print('vN22a 基线: 胜 %d/%d, 钱差 均 %+.0f' % (sum(1 for x in bd if x > 0), len(bd), st.mean(bd)))
for f in sys.argv[1:]:
    k = json.load(open(f)); r = [play(k, tp, s) for tp in TAPES for s in (0, 1)]
    d = [m - o for m, o in r]; dd = [x - y for x, y in zip(d, bd)]
    print('%-22s 胜 %d/%d | 钱差 均 %+7.0f | 配对 Δ %+7.0f ± %-6.0f 正 %d/%d | 我方钱 %+.0f 对手 %+.0f' % (
        os.path.basename(f), sum(1 for x in d if x > 0), len(d), st.mean(d), st.mean(dd),
        st.stdev(dd)/len(dd)**0.5 if len(dd) > 1 else 0, sum(1 for x in dd if x > 0), len(dd),
        st.mean(a for a, _ in r) - st.mean(a for a, _ in base), st.mean(b for _, b in r) - st.mean(b for _, b in base)))
