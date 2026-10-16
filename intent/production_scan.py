# -*- coding: utf-8 -*-
# 产能扫描(0919): 对一个 record_live_pool 池重放 N 局, 记双方 毛/奶/蛋 产出、CARE/FEED 次数、是否切进语料带, 分「切带 / 未切」两组报 ⇒ 判断语料续带是否系统性少照料(毛 86 vs 132 型)。
#   用法: PKG=<包> POOL=<池目录> [N=48] [NPROC=8] python intent/production_scan.py
import os, sys, json, glob, random, importlib.util, multiprocessing as mp, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; POOL = os.environ['POOL']; N = int(os.environ.get('N', '48')); NPROC = int(os.environ.get('NPROC', '8'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def one(f):
    import kagsim
    r = json.load(open(f)); opp_seat = int(r['seat']); me = 1 - opp_seat; tape = r['tape']
    spec = importlib.util.spec_from_file_location('ours_ps', PKG); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
    try: A._state.clear()
    except Exception: pass
    A._J1.pop('repicks', None)
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(int(r['seed'])); care = 0
    for t in range(719):
        o = g.observe(me); o['step'] = t
        try: a = A.agent(o, None)
        except Exception: a = dict(PASS)
        for w in [a.get('farmer') or []] + list(a.get('hands') or []):
            if w and w[0] == 'CARE': care += 1
        b = tape[t] if t < len(tape) and tape[t] else dict(PASS); acts = {me: a, opp_seat: b}; g.step(acts[0], acts[1])
    fm = g.observe(0)['farms']; tm = g.telemetry(me); to = g.telemetry(opp_seat); kagsim.set_shop_schedule([])
    rp = A._J1.get('repicks', []); switched = any(x['to'] >= 10000 for x in rp)
    return {'win': fm[me]['money'] > fm[opp_seat]['money'], 'margin': fm[me]['money'] - fm[opp_seat]['money'], 'switched': switched, 'care': care,
            'wool': (tm['produced_by_item'].get('WOOL', 0), to['produced_by_item'].get('WOOL', 0)), 'milk': (tm['produced_by_item'].get('MILK', 0), to['produced_by_item'].get('MILK', 0)), 'egg': (tm['produced_by_item'].get('EGG', 0), to['produced_by_item'].get('EGG', 0))}


if __name__ == '__main__':
    fs = sorted(glob.glob(POOL + '/*.json')); random.Random(3).shuffle(fs); fs = fs[:N]
    with mp.Pool(NPROC, maxtasksperchild=8) as pool: res = pool.map(one, fs, chunksize=1)
    for label, grp in (('切进语料带', [r for r in res if r['switched']]), ('未切(路线)', [r for r in res if not r['switched']])):
        if not grp: print(label, '0 局'); continue
        print('%s %d 局: 胜率 %.0f%% 差额中位 %+.0f | 毛 我/对 中位 %d/%d | 奶 %d/%d | 蛋 %d/%d | CARE 中位 %d' % (label, len(grp), 100 * sum(r['win'] for r in grp) / len(grp), st.median(r['margin'] for r in grp),
              st.median(r['wool'][0] for r in grp), st.median(r['wool'][1] for r in grp), st.median(r['milk'][0] for r in grp), st.median(r['milk'][1] for r in grp), st.median(r['egg'][0] for r in grp), st.median(r['egg'][1] for r in grp), st.median(r['care'] for r in grp)))
