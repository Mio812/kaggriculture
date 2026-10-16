# -*- coding: utf-8 -*-
"""VN40_BUILD 09-08 门: 【用 vN22a 自己走出来的轨迹当计划, vN40a 跟踪它】。
尺子 = 12 条天梯录带(我方席 0, 真店, 719 步, 配对)。判据: 跟踪的均钱差 >= vN22a 均钱差 - 2000。

每条带一次性做两件事:
  ① 跑 vN22a, 记终局钱 + 提计划(extract_plan_from_run)
  ② 跑 vN40a 装上那份计划, 记终局钱 + 从模块里取偏差台账 _PLANDEV
最后报: 逐带钱差 / 均值 / 配对 Δ / 逐日逐目标的平均绝对偏差 / agent() 计时。

用法: python track_gate.py [--knobs '{"pv_plant":1.0}'] [--tapes 3] [--out out.json]
"""
import argparse, glob, json, os, statistics as st, sys, time

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/vn40_lab')

DEV = '/home/mio/kaggriculture/dev'
TAPEDIR = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
SPECIES = ('COW', 'SHEEP', 'GOOSE')


def play_with_plan(agent_file, tape, plan_path, seat=0, knobs=None, steps=719):
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tape
    os.environ['PLAN_FILE'] = plan_path or ''
    a = GA.load_agent(os.path.join(DEV, agent_file), 'c')
    a._P['plan_file'] = plan_path or ''
    if knobs:
        a._P.update(knobs)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(int(json.load(open(tape))['seed']))
    ts = []
    for _ in range(steps):
        ob = g.observe(seat)
        t0 = time.perf_counter()
        act = a.agent(ob)
        ts.append(time.perf_counter() - t0)
        opp = b.agent(g.observe(1 - seat))
        g.step(act, opp) if seat == 0 else g.step(opp, act)
    f = g.observe(seat)['farms']
    dev = list(getattr(a, '_PLANDEV', {}).get('rows', []))
    return {'me': f[seat]['money'], 'op': f[1 - seat]['money'],
            'diff': f[seat]['money'] - f[1 - seat]['money'], 'dev': dev, 't': ts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--parent', default='vN22a.py')
    ap.add_argument('--cand', default='vN40a.py')
    ap.add_argument('--knobs', default='')
    ap.add_argument('--tapes', type=int, default=0, help='只跑前 N 条(0 = 全部 12 条)')
    ap.add_argument('--plandir', default='/mnt/d/kaggle/kaggriculture/vn40_lab/plans/vN22a')
    ap.add_argument('--out', default='/mnt/d/kaggle/kaggriculture/vn40_lab/track_gate_out.json')
    ap.add_argument('--reuse', action='store_true', help='复用已有计划文件, 不重跑父版本提计划')
    ap.add_argument('--basis', default='tiles', choices=['tiles', 'stock'], help='计划里 plant 的口径')
    a = ap.parse_args()
    knobs = json.loads(a.knobs) if a.knobs else None
    import extract_plan_from_run as EX

    tapes = sorted(glob.glob(os.path.join(TAPEDIR, '*.json')))
    assert len(tapes) == 12, '录带数 %d != 12' % len(tapes)
    if a.tapes:
        tapes = tapes[:a.tapes]
    os.makedirs(a.plandir, exist_ok=True)

    rows, alldev, allt = [], [], []
    for tp in tapes:
        key = os.path.basename(tp).split('_')[0]
        pth = os.path.join(a.plandir, key + '.json')
        if a.reuse and os.path.exists(pth):
            plan = json.load(open(pth))
            par = {'me': plan['meta']['final_money'], 'op': plan['meta']['opp_money']}
            par['diff'] = par['me'] - par['op']
        else:
            plan, par = EX.run_and_extract(a.parent, tp, 0, None, basis=a.basis)
            json.dump(plan, open(pth, 'w'), indent=1)
        trk = play_with_plan(a.cand, tp, pth, 0, knobs)
        allt += trk['t']
        rows.append({'tape': key, 'par_me': par['me'], 'par_op': par['op'], 'par_diff': par['diff'],
                     'trk_me': trk['me'], 'trk_op': trk['op'], 'trk_diff': trk['diff'],
                     'd': trk['diff'] - par['diff']})
        alldev.append({'tape': key, 'dev': trk['dev']})
        print('%-11s parent me=%8.0f op=%8.0f diff=%+9.0f | track me=%8.0f op=%8.0f diff=%+9.0f | Δ=%+8.0f'
              % (key, par['me'], par['op'], par['diff'], trk['me'], trk['op'], trk['diff'], rows[-1]['d']))

    n = len(rows)
    pd = [r['par_diff'] for r in rows]; td = [r['trk_diff'] for r in rows]
    dd = [r['d'] for r in rows]
    se = (st.stdev(dd) / n ** 0.5) if n > 1 else 0.0
    print('-' * 100)
    print('父 vN22a  均我方钱 %8.0f  均对手钱 %8.0f  均钱差 %+9.0f' % (
        st.mean(r['par_me'] for r in rows), st.mean(r['par_op'] for r in rows), st.mean(pd)))
    print('跟踪 vN40a 均我方钱 %8.0f  均对手钱 %8.0f  均钱差 %+9.0f' % (
        st.mean(r['trk_me'] for r in rows), st.mean(r['trk_op'] for r in rows), st.mean(td)))
    print('配对 Δ钱差 = %+.0f ± %.0f (n=%d, 正 %d/%d)   门 = >= -2000 : %s' % (
        st.mean(dd), se, n, sum(1 for x in dd if x > 0), n, 'PASS' if st.mean(dd) >= -2000 else 'FAIL'))
    print('agent() mean=%.2fms p99=%.2fms max=%.2fms' % (
        1000 * st.mean(allt), 1000 * sorted(allt)[int(0.99 * len(allt))], 1000 * max(allt)))

    # ---- 逐日偏差账: 计划 vs 实际(mean |dev| over tapes) ----
    print()
    print('逐日平均绝对偏差(计划 - 实际; 30 日 × %d 带; herd 用 own 口径, plant 用已种地块)' % n)
    hdr = '  %-9s %s' % ('day', ' '.join('%4d' % d for d in range(30)))
    print(hdr)
    def line(name, get):
        vals = []
        for d in range(30):
            xs = []
            for e in alldev:
                for r in e['dev']:
                    if r['day'] == d:
                        v = get(r)
                        if v is not None:
                            xs.append(abs(v))
            vals.append(st.mean(xs) if xs else None)
        print('  %-9s %s' % (name, ' '.join(('%4.1f' % v if v is not None else '   .') for v in vals)))
        return [v for v in vals if v is not None]
    tot = {}
    for c in CROPS:
        tot['plant ' + c] = line('pl ' + c[:5], lambda r, c=c: None if 'plant_plan' not in r else r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0))
        tot['stock ' + c] = line('st ' + c[:5], lambda r, c=c: None if 'plant_plan' not in r else r['plant_plan'].get(c, 0) - r['plant_got'].get(c, 0) - r['seeds'].get(c, 0))
    for s in SPECIES:
        tot['herd ' + s] = line('hd ' + s[:5], lambda r, s=s: None if 'herd_plan' not in r else r['herd_plan'].get(s, 0) - r['herd_got'].get(s, 0))
    tot['hands'] = line('hands', lambda r: (None if r['hands_plan'] is None else r['hands_plan'] - r['hands_got']))
    print()
    print('  全季平均绝对偏差: ' + '  '.join('%s=%.2f' % (k, st.mean(v)) for k, v in tot.items() if v))

    json.dump({'rows': rows, 'dev': alldev, 'knobs': knobs,
               'summary': {'par_diff': st.mean(pd), 'trk_diff': st.mean(td), 'paired': st.mean(dd), 'se': se}},
              open(a.out, 'w'))
    print('\nwrote %s' % a.out)


if __name__ == "__main__":
    main()
