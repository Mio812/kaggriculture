# -*- coding: utf-8 -*-
# 镜像局差距分解(0914):两席农场动作相同时, 钱差全在市场单。用 kagsim 按原局种子复现, 再把【对手的市场单】按类别逐类换进我方, 看我方终局钱的变化。
#   类别:SELL(全部卖单) / SELL_ORDER(只把我方卖单挪到最前) / BUY_PRODUCT / HIRE / BUY_SEED / BUY_ANIMAL / BUY_LAND / ALL(整份市场单)。
#   用法: python intent/market_swap.py <replay.json> [<replay.json> ...]
import os, sys, json, copy
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def tapes(replay):
    j = json.load(open(replay)); st = j['steps']
    seed = None
    for cand in (j.get('configuration') or {}, (j.get('info') or {})):
        if isinstance(cand, dict) and cand.get('seed') is not None: seed = int(cand['seed'])
    out = []
    for seat in (0, 1):
        t = []
        for i in range(719):
            a = (st[i + 1][seat].get('action') if i + 1 < len(st) else None) or PASS
            t.append({'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': [list(m) for m in (a.get('market') or [])]})
        out.append(t)
    fin = [st[-1][s].get('reward') for s in (0, 1)]
    return out, seed, fin, j


def play(seed, t0, t1):
    g = kagsim.Game(int(seed))
    for i in range(719):
        g.step(t0[i] if i < len(t0) else PASS, t1[i] if i < len(t1) else PASS)
    f = g.observe(0)['farms']; return float(f[0]['money']), float(f[1]['money'])


START = int(os.environ.get('SWAP_START', '144'))   # 只从这一步起换(step0 的 R42 洗单 BUY→SELL 顺序不能动, 否则开局崩)


def swap(mine, theirs, cat):
    out = []
    for i in range(719):
        m = mine[i]; t = theirs[i]
        a = copy.deepcopy(m)
        if i < START:
            out.append(a); continue
        if cat == 'ALL':
            a['market'] = copy.deepcopy(t['market'])
        elif cat == 'SELL_ORDER':
            a['market'] = [x for x in m['market'] if x and x[0] == 'SELL'] + [x for x in m['market'] if not (x and x[0] == 'SELL')]
        else:
            keep = [x for x in m['market'] if not (x and x[0] == cat)]
            take = [x for x in t['market'] if x and x[0] == cat]
            a['market'] = (take + keep)[:10] if cat == 'SELL' else (keep + take)[:10]
        out.append(a)
    return out


for rp in sys.argv[1:]:
    (T0, T1), seed, fin, j = tapes(rp)
    if seed is None:
        # 种子从池文件取
        import glob
        pf = glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes_mine/%s_s*.json' % os.path.basename(rp)[:-5])
        seed = int(json.load(open(pf[0]))['seed']); opp_seat = int(json.load(open(pf[0]))['seat'])
    else:
        opp_seat = None
    m0, m1 = play(seed, T0, T1)
    print('== %s 种子 %s 复现: 席0 %.0f 席1 %.0f (回放终局 %s)  换单起点 step %d' % (os.path.basename(rp), seed, m0, m1, fin, START))
    me = 1 - opp_seat if opp_seat is not None else (1 if fin[0] > fin[1] else 0)
    op = 1 - me
    base = (m0, m1)[me]
    print('   我方席 %d 基线 %.0f, 对手 %.0f, 差 %+.0f' % (me, base, (m0, m1)[op], base - (m0, m1)[op]))
    for cat in ('ALL', 'SELL', 'SELL_ORDER', 'BUY_PRODUCT', 'HIRE', 'BUY_SEED', 'BUY_ANIMAL', 'BUY_LAND'):
        T = [T0, T1]; T[me] = swap(T[me], T[op], cat)
        r = play(seed, T[0], T[1])
        print('   换入对手的 %-11s ⇒ 我 %.0f (%+.0f)  对手 %.0f  差 %+.0f' % (cat, r[me], r[me] - base, r[op], r[me] - r[op]))
