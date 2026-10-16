# -*- coding: utf-8 -*-
"""S6: vN22a 对上这 4 条新带, 双席各一局, 真城(用带自己的 seed + 回放里的真实开店序列)。

问的是: 「开环复制」还不还保得住这些对手的强度 —— 若保得住, 这个池子可以当自研版本的排名尺。
进程数 <= 3。
"""
import json
import multiprocessing as mp
import os
import sys

TAPES = sorted([os.path.join('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband', f)
                for f in os.listdir('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband') if f.endswith('.json')])
DEV = '/home/mio/kaggriculture/dev'
SHOPS = json.load(open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/shops.json'))


def play(args):
    tp, seat = args
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
    import kagsim
    import grand_arena as GA
    d = json.load(open(tp))
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'c')
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    kagsim.set_shop_schedule(SHOPS[d['ep']])
    g = kagsim.Game(int(d['seed']))
    kagsim.set_shop_schedule([])
    for _ in range(719):
        if seat == 0:
            g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
        else:
            g.step(b.agent(g.observe(0)), a.agent(g.observe(1)))
    f = g.observe(0)['farms']
    shops = list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])
    return {'ep': d['ep'], 'name': d['name'], 'seat': seat,
            'me': float(f[seat]['money']), 'op': float(f[1 - seat]['money']),
            'shops_match': shops == SHOPS[d['ep']], 'shops': shops}


if __name__ == '__main__':
    jobs = [(tp, s) for tp in TAPES for s in (0, 1)]
    with mp.Pool(3) as pool:
        out = pool.map(play, jobs)
    real = json.load(open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/real.json'))
    print('%-11s %-16s %5s %10s %10s %8s %-6s | %s' % (
        'ep', 'opponent', 'seat', 'vN22a$', 'tape$', 'delta', 'W/L', 'ladder real (vN22a / opp) delta'))
    w = 0
    for r in out:
        rr = real[r['ep']]
        print('%-11s %-16s %5d %10.0f %10.0f %+8.0f %-6s | %8.0f / %8.0f  %+8.0f  shops_ok=%s' % (
            r['ep'], str(r['name'])[:16], r['seat'], r['me'], r['op'], r['me'] - r['op'],
            'W' if r['me'] > r['op'] else 'L', rr['my'], rr['opp'], rr['my'] - rr['opp'], r['shops_match']))
        w += int(r['me'] > r['op'])
    print('vN22a vs tapes: %d W / %d games' % (w, len(out)))
    json.dump(out, open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/h2h.json', 'w'))
