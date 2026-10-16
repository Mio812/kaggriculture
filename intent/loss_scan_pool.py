# -*- coding: utf-8 -*-
# 面板池负局扫描(0918, USER「前期输了两把」⇒ 两局都是 d12 领先后 d15-24 输在支出):对一个 record_live_pool 池, 用「我方包 vs 对手带(同 seed 同店序)」逐局重放,
#   记每局 d12/d18/d24/d29 的钱差 + 我方 d12 后的买地/买牛/买肥/雇工数, 分「负局 / 胜局」两组报中位数 ⇒ 判断「投资型续带在负局里是否系统性出现」。
#   用法: PKG=<我方包> POOL=/mnt/d/kaggle/data/analysis/panel_v48_h7 [N=60] [NPROC=8] python intent/loss_scan_pool.py
import os, sys, json, glob, random, importlib.util, collections, statistics as st, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
PKG = os.environ['PKG']; POOL = os.environ['POOL']; N = int(os.environ.get('N', '60')); NPROC = int(os.environ.get('NPROC', '8'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def one(f):
    import kagsim
    r = json.load(open(f)); opp_seat = int(r['seat']); me = 1 - opp_seat; tape = r['tape']
    A = load(PKG, 'ours_scan')
    try: A._state.clear()
    except Exception: pass
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(int(r['seed']))
    diff = {}; buys = collections.Counter(); hires_late = 0
    for t in range(719):
        o = g.observe(me); o['step'] = t
        try: a = A.agent(o, None)
        except Exception: a = dict(PASS)
        b = tape[t] if t < len(tape) and tape[t] else dict(PASS)
        d = t // 24
        if d >= 12:
            for m in (a.get('market') or []):
                if not m: continue
                if m[0] == 'BUY_LAND': buys['land'] += 1
                elif m[0] == 'BUY_ANIMAL': buys[m[1][:3]] += int(m[2])
                elif m[0] == 'BUY_PRODUCT' and m[1] == 'FERTILIZER': buys['fert'] += int(m[2])
                elif m[0] == 'HIRE': hires_late += 1
        acts = {me: a, opp_seat: b}; g.step(acts[0], acts[1])
        if t % 24 == 23 and (t // 24) in (5, 11, 14, 17, 20, 23, 26):
            fm = g.observe(0)['farms']; diff[t // 24 + 1] = fm[me]['money'] - fm[opp_seat]['money']
    fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    final = fm[me]['money'] - fm[opp_seat]['money']
    ok = abs((r['opp_bank'] - r['bank']) - final) < 1.0
    return {'ep': r['ep'], 'won': int(final > 0), 'repro': ok, 'final': final, 'diff': diff, 'buys': dict(buys), 'hires_late': hires_late, 'my_bank': fm[me]['money'], 'opp_bank': fm[opp_seat]['money']}


if __name__ == '__main__':
    fs = sorted(glob.glob(POOL + '/*.json')); rec = [json.load(open(f)) for f in fs]
    losses = [f for f, r in zip(fs, rec) if r['won']]; wins = [f for f, r in zip(fs, rec) if not r['won']]
    random.Random(7).shuffle(wins); todo = losses[:N] + wins[:N]
    with mp.Pool(NPROC, maxtasksperchild=8) as pool: res = pool.map(one, todo, chunksize=1)
    print('池 %s: 负 %d 胜 %d, 扫描 负 %d / 胜 %d, 逐美元复现 %d/%d' % (os.path.basename(POOL), len(losses), len(wins), min(N, len(losses)), min(N, len(wins)), sum(r['repro'] for r in res), len(res)))
    for label, grp in (('负局', [r for r in res if not r['won']]), ('胜局', [r for r in res if r['won']])):
        if not grp: continue
        print('== %s %d 局: 终差中位 %+.0f' % (label, len(grp), st.median(r['final'] for r in grp)))
        print('   钱差中位 by day:', {d: round(st.median(r['diff'].get(d, 0) for r in grp)) for d in (6, 12, 15, 18, 21, 24, 27)})
        lead12 = sum(1 for r in grp if r['diff'].get(12, 0) > 0); print('   d12 领先的局: %d/%d;d12 领先且终负: %d' % (lead12, len(grp), sum(1 for r in grp if r['diff'].get(12, 0) > 0 and r['final'] < 0)))
        for k in ('land', 'COW', 'SHE', 'GOO', 'fert'):
            vals = [r['buys'].get(k, 0) for r in grp]; print('   d12 后买 %-5s 中位 %3.0f 均 %5.1f  (>0 的局 %d)' % (k, st.median(vals), sum(vals) / len(vals), sum(1 for v in vals if v > 0)))
        print('   d12 后雇工次数 中位 %.0f' % st.median(r['hires_late'] for r in grp))
    json.dump(res, open(POOL + '_scan.json', 'w'))
