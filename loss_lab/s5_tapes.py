# -*- coding: utf-8 -*-
"""S5: 把这 4 局对手的 719 步动作流做成标准录带, 写到 **新目录** ladder_opp_tapes_ourband/。

schema 与 tape_lab/tape_build.py 逐字段一致: {ep, seed, name, h100, sim_to_r5, first_div, tape}
  sim_to_r5 = 同局内 对手动作 == 我方(vN22a)动作 的步数比例   (我方在场, 与 tape_build.py 同口径)
验收 = 双方录带原样喂 kagsim, 终局钱必须与回放 rewards 逐元相同。
另: 逐带互比前 150 步, 并与已知 r5 家族 h100 765581bf 比对, 判是否同一策略族。
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim  # noqa: E402

EPS = ['105870797', '105828238', '105827275', '105820809']
OUT = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
R5_H100 = '765581bf6ac6ab48'
BAND = {'105870797': 1378, '105828238': 1267, '105827275': 1085, '105820809': 1139}


def main():
    os.makedirs(OUT, exist_ok=True)
    tapes = {}
    print('%-11s %-16s %11s %-8s %8s %6s %-9s %s' % (
        'ep', 'opponent', 'seed', 'h100_6', 'sim_vN22a', 'fdiv', 'replay', 'money sim vs rec (seat0/seat1)'))
    for ep in EPS:
        R = core.load(ep)
        me, op = R['me'], R['op']
        a_op, a_me = R['a'][op], R['a'][me]
        assert not any(x is None for x in a_op + a_me), 'None action in %s' % ep
        same = sum(1 for x, y in zip(a_op, a_me) if x == y)
        fd = next((i for i, (x, y) in enumerate(zip(a_op, a_me)) if x != y), core.STEPS)
        d = {'ep': str(ep), 'seed': R['seed'], 'name': R['names'][op],
             'h100': hashlib.sha1(json.dumps(a_op[:100], sort_keys=True,
                                             separators=(',', ':')).encode()).hexdigest()[:16],
             'sim_to_r5': same / float(core.STEPS), 'first_div': fd, 'tape': a_op}
        g = kagsim.Game(R['seed'])
        for t in range(core.STEPS):
            g.step(R['a'][0][t], R['a'][1][t])
        f = g.observe(0)['farms']
        m = [float(f[0]['money']), float(f[1]['money'])]
        rec = [float(x) for x in R['rewards']]
        ok = all(abs(m[i] - rec[i]) < 1e-6 for i in (0, 1))
        fp = os.path.join(OUT, '%s_%s.json' % (ep, d['h100'][:6]))
        if ok:
            with open(fp, 'w') as fh:
                json.dump(d, fh)
        print('%-11s %-16s %11d %-8s %8.4f %6d %-9s %.0f/%.0f vs %.0f/%.0f -> %s' % (
            ep, str(d['name'])[:16], d['seed'], d['h100'][:6], d['sim_to_r5'], d['first_div'],
            'EXACT' if ok else 'MISMATCH', m[0], m[1], rec[0], rec[1],
            os.path.basename(fp) if ok else 'NOT WRITTEN'))
        tapes[ep] = d
    # 互比
    print('\n-- 前 150 步逐对相同率(同一策略族的判据) --')
    print('%-11s %-16s %5s %s' % ('ep', 'name', 'band', '  '.join('%-11s' % e for e in EPS)))
    for a in EPS:
        row = []
        for b in EPS:
            n = sum(1 for x, y in zip(tapes[a]['tape'][:150], tapes[b]['tape'][:150]) if x == y)
            row.append('%3d/150' % n)
        print('%-11s %-16s %5d %s' % (a, str(tapes[a]['name'])[:16], BAND[a],
                                      '  '.join('%-11s' % c for c in row)))
    print('\n-- h100 与 r5 家族(765581bf)比对 --')
    for a in EPS:
        print('  %s %-16s h100=%s  %s' % (a, str(tapes[a]['name'])[:16], tapes[a]['h100'],
                                          'SAME AS r5' if tapes[a]['h100'] == R5_H100 else 'different from r5'))
    # 也和已有池里的带比 h100
    seen = {}
    for d_ in ('/mnt/d/kaggle/data/analysis/ladder_opp_tapes', '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new',
               '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top'):
        if not os.path.isdir(d_):
            continue
        for f in os.listdir(d_):
            if f.endswith('.json'):
                j = json.load(open(os.path.join(d_, f)))
                seen.setdefault(j['h100'], []).append(j.get('name'))
    print('\n-- 与旧池(2400+ 段)的 h100 交集 --')
    for a in EPS:
        h = tapes[a]['h100']
        print('  %s h100=%s -> %s' % (a, h[:8], seen.get(h, 'NOT in old pools')))


if __name__ == '__main__':
    main()
