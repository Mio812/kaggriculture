# -*- coding: utf-8 -*-
"""批量造计划文件: 12 条天梯录带 x {vN22a 自己, r5s4} + 一条 keiz 回放, 各三档粒度。
每对 (agent, tape) 只跑一局(hour 粒度), run/day 由 regranulate 从同一份数据推出, 逐日逐品总量不变。
"""
import argparse, glob, json, os, sys

sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/mpc_lab')
import extract_plan as EP

LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
KEIZ = [('105458810', 'keiz'), ('105462264', 'keiz')]


def save(plan, name):
    p = os.path.join(LAB, 'plans', name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(plan, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tot = sum(sum(w[2] for w in ws) for e in plan['days'] for ws in e['sell'].values() if not any(isinstance(w[2], str) for w in ws))
    nw = sum(len(ws) for e in plan['days'] for ws in e['sell'].values())
    print('  %-38s windows=%-4d units=%-5d' % (name, nw, tot))
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--skip-tapes', action='store_true')
    ap.add_argument('--skip-keiz', action='store_true')
    a = ap.parse_args()

    if not a.skip_tapes:
        for tp in TAPES:
            seed = json.load(open(tp))['seed']
            print('== tape %s seed %d' % (os.path.basename(tp), seed))
            for agent, tag, issued in (('vN22a.py', 'vN22a_self', False), ('vN22a.py', 'vN22a_issued', True),
                                       ('v_r5s4pkg.py', 'r5s4', False)):
                ns = argparse.Namespace(src='kagsim', agent=agent, tape=tp, seat=0, seed=None, knobs=None,
                                        issued=issued, granularity='hour', out='x', quiet=True)
                pl = EP.from_kagsim(ns)
                save(pl, '%s_%d.json' % (tag, seed))
                for g in ('run', 'day'):
                    save(EP.regranulate(pl, g), '%s_%d_%s.json' % (tag, seed, g))

    if not a.skip_keiz:
        for ep, team in KEIZ:
            f = '/mnt/d/kaggle/data/live_gold/%s.json' % ep
            if not os.path.exists(f):
                print('missing', f); continue
            print('== keiz replay %s' % ep)
            ns = argparse.Namespace(src='replay', replay=f, team=team, approx=False, validate=False,
                                    granularity='hour', out='x', quiet=True)
            pl = EP.from_replay_engine(ns)
            print('   seat=%d money=%s reward=%s match=%s' % (pl['meta']['player'], pl['meta']['final_money'],
                                                              pl['meta']['replay_reward'], pl['meta']['money_match']))
            save(pl, 'keiz_%s.json' % ep)
            for g in ('run', 'day'):
                save(EP.regranulate(pl, g), 'keiz_%s_%s.json' % (ep, g))


main()
