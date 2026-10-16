# -*- coding: utf-8 -*-
"""keiz_h2h.py — 标准消费路径下的对局表: 我方 agent vs keiz 录带(TAPE_FILE + dev/tape_agent.py),
城 = 带自带 seed(kagsim 默认真实开店), 719 步, 我方席 0 与 1 各一局。

同时报「弱化副本」差: keiz 在原回放里的钱 (反应式) vs 同一条流当录带打我方 agent 时的钱 (开环)。
只读, 不写任何带; 单进程顺序跑。
"""
import glob
import json
import os
import sys
import time

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim  # noqa: E402
import grand_arena as GA  # noqa: E402

DEV = '/home/mio/kaggriculture/dev'
TAPES = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top'
STEPS = 719
CANDS = sys.argv[1:] or ['vN22a.py', 'v_r5s4pkg.py']
META = {r['ep']: r for r in json.load(open('/mnt/d/kaggle/kaggriculture/tape_lab/keiz_tapes_meta.json'))}


def play(cand_path, tape_path, seed, cand_seat):
    os.environ['TAPE_FILE'] = tape_path
    a = GA.load_agent(cand_path, 'c')
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(int(seed))
    for _ in range(STEPS):
        if cand_seat == 0:
            g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else:
            g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    f = g.observe(0)['farms']
    return float(f[cand_seat]['money']), float(f[1 - cand_seat]['money'])


def main():
    files = sorted(glob.glob(os.path.join(TAPES, '*.json')))
    t0 = time.time()
    for cand in CANDS:
        cp = os.path.join(DEV, cand)
        print('\n===== %s  vs  keiz 6 带 (城 = 带自带 seed, kagsim 默认开店, 719 步) =====' % cand)
        print('%-11s %10s %4s | %9s %9s %6s | %9s %9s %6s | %s' % (
            'ep', 'seed', 'rseat', '我方(席0)', '带(席1)', '判', '我方(席1)', '带(席0)', '判', '两席合计'))
        W = L = 0
        dme = []
        dtape = []
        for p in files:
            ep = os.path.basename(p).split('_')[0]
            seed = json.load(open(p))['seed']
            m0, t0_ = play(cp, p, seed, 0)
            m1, t1_ = play(cp, p, seed, 1)
            w0 = 'W' if m0 > t0_ else ('L' if m0 < t0_ else 'D')
            w1 = 'W' if m1 > t1_ else ('L' if m1 < t1_ else 'D')
            W += (w0 == 'W') + (w1 == 'W')
            L += (w0 == 'L') + (w1 == 'L')
            dme += [m0, m1]
            dtape += [t0_, t1_]
            print('%-11s %10d %4d | %9.0f %9.0f %6s | %9.0f %9.0f %6s | %dW-%dL' % (
                ep, seed, META[ep]['seat'], m0, t0_, w0, m1, t1_, w1,
                (w0 == 'W') + (w1 == 'W'), (w0 == 'L') + (w1 == 'L')))
        n = len(dme)
        print('合计 %dW-%dL (%d 局)  我方均钱 $%.0f  带均钱 $%.0f  均差 $%+.0f' % (
            W, L, n, sum(dme) / n, sum(dtape) / n, sum(a - b for a, b in zip(dme, dtape)) / n))
        # 弱化副本
        print('-- 弱化副本(反应 -> 开环)差:')
        rec = [META[os.path.basename(p).split('_')[0]]['tape_rec'] for p in files]
        pertape = [(dtape[2 * i] + dtape[2 * i + 1]) / 2.0 for i in range(len(files))]
        for i, p in enumerate(files):
            ep = os.path.basename(p).split('_')[0]
            print('   %-11s 原回放 keiz $%8.0f  ->  当带打 %s 均 $%8.0f   Δ $%+8.0f (%+.1f%%)' % (
                ep, rec[i], cand, pertape[i], pertape[i] - rec[i], 100.0 * (pertape[i] - rec[i]) / rec[i]))
        print('   均值: 原回放 $%.0f -> 当带 $%.0f  Δ $%+.0f (%+.1f%%)' % (
            sum(rec) / len(rec), sum(pertape) / len(pertape),
            sum(pertape) / len(pertape) - sum(rec) / len(rec),
            100.0 * (sum(pertape) / len(pertape) - sum(rec) / len(rec)) / (sum(rec) / len(rec))))
    print('\n(%.1fs)' % (time.time() - t0))


if __name__ == '__main__':
    main()
