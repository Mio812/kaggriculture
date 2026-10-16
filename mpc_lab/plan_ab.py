# -*- coding: utf-8 -*-
"""计划驱动卖单的成对 A/B: 12 条真实天梯录带(各自城, 我方席 0, 真开店, 719 步)。
父版本 = vN22a(无计划); 各变体 = vN25a + 某份计划 + plan_sell_mode。
每个变体与父版本在同一条录带上配对, 报「钱差(我-对手)」的配对差 + 计划执行台账。
用法: python plan_ab.py [--configs a,b,c] [--tapes N] [--procs 3]
"""
import argparse, glob, json, os, statistics as st, sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT', 'CARROT')
SHOW = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO', 'FERTILIZER', 'WHEAT')

# (名字, agent 文件, 计划模板(可含 {seed}; None = 不装计划), plan_sell_mode)
CONFIGS = [
    ('parent_vN22a',    'vN22a.py', None, 0),
    ('T0_noplan',       'vN25a.py', None, 0),
    # T1 自跟踪
    ('T1_self_h_m0',    'vN25a.py', 'plans/vN22a_self_{seed}.json', 0),
    ('T1_issued_h_m0',  'vN25a.py', 'plans/vN22a_issued_{seed}.json', 0),
    ('T1_self_d_m0',    'vN25a.py', 'plans/vN22a_self_{seed}_day.json', 0),
    ('T1_self_d_m1',    'vN25a.py', 'plans/vN22a_self_{seed}_day.json', 1),
    # T2 r5s4 卖出日程
    ('T2_r5s4_h_m0',    'vN25a.py', 'plans/r5s4_{seed}.json', 0),
    ('T2_r5s4_h_m1',    'vN25a.py', 'plans/r5s4_{seed}.json', 1),
    ('T2_r5s4_d_m0',    'vN25a.py', 'plans/r5s4_{seed}_day.json', 0),
    ('T2_r5s4_d_m1',    'vN25a.py', 'plans/r5s4_{seed}_day.json', 1),
    # T3 keiz 卖出日程
    ('T3_keiz_h_m0',    'vN25a.py', 'plans/keiz_105458810.json', 0),
    ('T3_keiz_h_m1',    'vN25a.py', 'plans/keiz_105458810.json', 1),
    ('T3_keiz_d_m0',    'vN25a.py', 'plans/keiz_105458810_day.json', 0),
    ('T3_keiz_d_m1',    'vN25a.py', 'plans/keiz_105458810_day.json', 1),
    # T4/T5 LP 计划
    ('T4_lp_diff_m0',   'vN25a.py', 'plans/lp_vs_r5_diff.json', 0),
    ('T4_lp_diff_m1',   'vN25a.py', 'plans/lp_vs_r5_diff.json', 1),
    ('T5_lp_own_m0',    'vN25a.py', 'plans/lp_vs_r5_own.json', 0),
    ('T5_lp_own_m1',    'vN25a.py', 'plans/lp_vs_r5_own.json', 1),
    # T6 只改时点的傻计划
    ('T6_night2123',    'vN25a.py', 'plans/night2123_all.json', 0),
    ('T6_night21',      'vN25a.py', 'plans/night21_all.json', 0),
    # T7 手写示例(莓 h17 定量 / 奶蛋毛肥 h23 清仓 / 麦一律不卖 / 瓜 h12-20 摊 12)
    ('T7_example_m0',   'vN25a.py', 'plans/example_minimal.json', 0),
    ('T7_example_m1',   'vN25a.py', 'plans/example_minimal.json', 1),
]


def play(job):
    name, agent_file, plan_path, mode, tape = job
    os.environ['TAPE_FILE'] = tape
    os.environ.pop('PLAN_FILE', None)
    a = GA.load_agent(os.path.join(DEV, agent_file), 'c')
    if plan_path:
        a._P['plan_file'] = plan_path
        a._P['plan_sell_mode'] = mode
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    seed = json.load(open(tape))['seed']
    g = kagsim.Game(seed)
    for _ in range(719):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    f = g.observe(0)['farms']
    t = g.telemetry(0)
    ps = dict(getattr(a, '_PLANSTAT', {}) or {})
    return name, {'tape': os.path.basename(tape), 'me': f[0]['money'], 'opp': f[1]['money'],
                  'sold': {k: t['sold_by_item'].get(k, 0) for k in ITEMS},
                  'sold_units': t['sold_units'], 'rev': t['sell_revenue'],
                  'disc': sum(t['discarded_by_item'].values()),
                  'disc_by': {k: v for k, v in t['discarded_by_item'].items() if v},
                  'sell_dead': t['sell_dead_units'], 'shed_disc': t['shed_discarded_units'],
                  'spend': t['total_spend'],
                  'ps': {'ask': ps.get('ask', 0), 'got': ps.get('got', 0), 'hours': ps.get('hours', 0),
                         'short_hours': ps.get('short_hours', 0), 'short_units': ps.get('short_units', 0),
                         'by_item': ps.get('by_item', {})}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--configs', default='')
    ap.add_argument('--tapes', type=int, default=len(TAPES))
    ap.add_argument('--procs', type=int, default=3)
    ap.add_argument('--out', default=os.path.join(LAB, 'plan_ab_out.json'))
    a = ap.parse_args()
    tapes = TAPES[:a.tapes]
    cfgs = CONFIGS if not a.configs else [c for c in CONFIGS if c[0] in a.configs.split(',')]
    jobs = []
    for name, af, tmpl, mode in cfgs:
        for tp in tapes:
            seed = json.load(open(tp))['seed']
            pp = None
            if tmpl:
                pp = os.path.join(LAB, tmpl.format(seed=seed))
                assert os.path.exists(pp), '缺计划文件 %s' % pp
            jobs.append((name, af, pp, mode, tp))

    res = {}
    if a.procs > 1:
        import multiprocessing as mp
        with mp.Pool(a.procs) as pool:
            for name, r in pool.imap_unordered(play, jobs, chunksize=1):
                res.setdefault(name, []).append(r)
    else:
        for j in jobs:
            name, r = play(j)
            res.setdefault(name, []).append(r)
    for k in res:
        res[k].sort(key=lambda r: r['tape'])

    par = res.get('parent_vN22a')
    hdr = ('%-16s %9s %9s %5s | %12s %6s | ' % ('配置', '我方钱', 'Δ钱差', '胜', 'Δ钱差vs父', '配对正')
           + ' '.join('%5s' % s for s in ('莓', '奶', '毛', '蛋', '瓜', '茄', '肥', '麦', '总量'))
           + ' %6s %6s' % ('丢弃', '空卖'))
    print('\n' + hdr)
    print('-' * len(hdr))
    for name, _, _, _ in cfgs:
        r = res.get(name)
        if not r:
            continue
        d = [x['me'] - x['opp'] for x in r]
        line = '%-16s %9.0f %+9.0f %3d/%2d | ' % (name, st.mean(x['me'] for x in r), st.mean(d),
                                                  sum(1 for v in d if v > 0), len(d))
        if par is not None and name != 'parent_vN22a':
            dp = [x['me'] - x['opp'] for x in par]
            dd = [u - v for u, v in zip(d, dp)]
            se = st.stdev(dd) / len(dd) ** 0.5 if len(dd) > 1 else 0.0
            line += '%+8.0f±%-4.0f %3d/%2d | ' % (st.mean(dd), se, sum(1 for v in dd if v > 0), len(dd))
        else:
            line += '%12s %6s | ' % ('-', '-')
        line += ' '.join('%5.0f' % st.mean(x['sold'][k] for x in r) for k in SHOW)
        line += ' %5.0f' % st.mean(x['sold_units'] for x in r)
        line += ' %6.1f %6.1f' % (st.mean(x['disc'] for x in r), st.mean(x['sell_dead'] for x in r))
        print(line)

    print('\n计划执行台账(每局均值; ask=计划要卖的件数, got=库存允许的件数, 缺口小时=计划量>库存的小时数)')
    print('%-16s %8s %8s %7s %8s %9s   %s' % ('配置', '出单小时', 'ask', 'got', '缺口小时', '缺口件数', '缺口最大的三个品(缺口小时数)'))
    for name, _, _, _ in cfgs:
        r = res.get(name)
        if not r or not r[0]['ps'].get('hours'):
            continue
        agg = {}
        for x in r:
            for it, v in (x['ps']['by_item'] or {}).items():
                a3 = agg.setdefault(it, [0, 0, 0])
                a3[0] += v[0]; a3[1] += v[1]; a3[2] += v[2]
        top = sorted(agg.items(), key=lambda kv: -kv[1][2])[:3]
        print('%-16s %8.0f %8.0f %7.0f %8.1f %9.1f   %s' % (
            name, st.mean(x['ps']['hours'] for x in r), st.mean(x['ps']['ask'] for x in r),
            st.mean(x['ps']['got'] for x in r), st.mean(x['ps']['short_hours'] for x in r),
            st.mean(x['ps']['short_units'] for x in r),
            ', '.join('%s %.0f/%.0f(缺%.0fh)' % (k, v[1] / len(r), v[0] / len(r), v[2] / len(r)) for k, v in top)))

    json.dump(res, open(a.out, 'w'), indent=1)
    print('\n-> %s' % a.out)


if __name__ == '__main__':
    main()
