# 任意我方 agent 模块 vs 12 条真实天梯录带(各自城, 真店, 719 步, 席 0); 并排打印规划器(诚实条件 JSON)在同城的钱差, 供预算判据「规划器 vs r5s4」。
import os, sys, json, glob, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'; ME = sys.argv[1] if len(sys.argv) > 1 else 'v_r5s4pkg.py'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
PLAN = {}
for f in glob.glob('/mnt/d/kaggle/data/search/planner_proto_v2_W1_online_e24_h168_pwin_s4_tape_agent_t0_K17_sc3_tv1_s*_real.json'):
    for r in json.load(open(f)): PLAN[r['seed']] = r
rows = []
for tp in TAPES:
    os.environ['TAPE_FILE'] = tp; meta = json.load(open(tp)); seed = meta['seed']
    a = GA.load_agent(os.path.join(DEV, ME), 'c'); b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o'); g = kagsim.Game(seed)
    for _ in range(719): g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    f = g.observe(0)['farms']; me, op = f[0]['money'], f[1]['money']
    p = PLAN.get(seed); pl = (p['planned'][0] - p['planned'][1]) if p else None; pb = (p['base'][0] - p['base'][1]) if p else None
    rows.append((meta['name'][:18], seed, me, op, me - op, pb, pl))
print('%-18s %-11s %8s %8s %9s | %9s %9s' % ('对手', 'seed', ME[:8] + '钱', '对手钱', ME[:8] + '差', 'vN18c差', '规划器差'))
for n, s, me, op, d, pb, pl in rows: print('%-18s %-11d %8.0f %8.0f %+9.0f | %+9s %+9s' % (n, s, me, op, d, pb if pb is None else round(pb), pl if pl is None else round(pl)))
d = [r[4] for r in rows]; pl = [r[6] for r in rows if r[6] is not None]; pb = [r[5] for r in rows if r[5] is not None]
print('%s: 均钱差 %+.0f, 胜 %d/%d, 均钱 %.0f | vN18c plain: 均钱差 %+.0f, 胜 %d/%d | 规划器(诚实): 均钱差 %+.0f, 胜 %d/%d' % (ME, st.mean(d), sum(1 for x in d if x > 0), len(d), st.mean(r[2] for r in rows), st.mean(pb), sum(1 for x in pb if x > 0), len(pb), st.mean(pl), sum(1 for x in pl if x > 0), len(pl)))
