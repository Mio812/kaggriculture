# -*- coding: utf-8 -*-
"""量三个工程约束在计划模式下被顶到什么程度: 10 单上限 / 仓库 100 上限 / feed_keep 地板。"""
import glob, json, os, statistics as st, sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))[:4]
CFG = [('parent_vN22a', 'vN22a.py', None, 0),
       ('T2_r5s4_h_m0', 'vN25a.py', 'plans/r5s4_{seed}.json', 0),
       ('T4_lp_diff_m0', 'vN25a.py', 'plans/lp_vs_r5_diff.json', 0),
       ('T5_lp_own_m0', 'vN25a.py', 'plans/lp_vs_r5_own.json', 0),
       ('T6_night21', 'vN25a.py', 'plans/night21_all.json', 0)]

print('%-16s %8s %8s %9s %9s %8s %9s' % ('配置', '满10单h', '卖单/h', '仓满h', '仓峰值', '丢弃', '麦被地板挡'))
for name, af, tmpl, mode in CFG:
    rows = []
    for tp in TAPES:
        seed = json.load(open(tp))['seed']
        os.environ['TAPE_FILE'] = tp
        os.environ.pop('PLAN_FILE', None)
        a = GA.load_agent(os.path.join(DEV, af), 'c')
        if tmpl:
            a._P['plan_file'] = os.path.join(LAB, tmpl.format(seed=seed))
            a._P['plan_sell_mode'] = mode
        b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
        g = kagsim.Game(seed)
        full10 = 0; nsell = 0; shedfull = 0; peak = 0
        for _ in range(719):
            ob = g.observe(0)
            act = a.agent(ob)
            tot = sum(ob['private']['shed'].values())
            peak = max(peak, tot)
            if tot >= 100:
                shedfull += 1
            m = act.get('market') or []
            if len(m) >= 10:
                full10 += 1
            nsell += sum(1 for o in m if o[0] == 'SELL')
            g.step(act, b.agent(g.observe(1)))
        t = g.telemetry(0)
        ps = getattr(a, '_PLANSTAT', {}) or {}
        bi = ps.get('by_item', {})
        rows.append((full10, nsell / 719.0, shedfull, peak, sum(t['discarded_by_item'].values()),
                     (bi.get('WHEAT', [0, 0, 0])[0] - bi.get('WHEAT', [0, 0, 0])[1])))
    print('%-16s %8.1f %8.2f %9.1f %9.0f %8.1f %9.1f' % (
        name, st.mean(r[0] for r in rows), st.mean(r[1] for r in rows), st.mean(r[2] for r in rows),
        max(r[3] for r in rows), st.mean(r[4] for r in rows), st.mean(r[5] for r in rows)))
