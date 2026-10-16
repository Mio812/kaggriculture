# -*- coding: utf-8 -*-
# 终局剩余库存账(0914):vT7 坐我方原席位 vs 41 局天梯对手录带(原局种子), 记录 step 712 与终局(719 后)的仓+手持库存、终局价、按终局价折算的剩余价值,
#   以及 712-718 路线自己的卖单量 ⇒ 给「终局清仓搜索」外壳定上限。用法: python intent/vt7_terminal_leftover.py [ENV=..]
import os, sys, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import agent_vs_pool as AVP
AN = '/mnt/d/kaggle/data/analysis'
POOL = sorted(f for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine,ladder_opp_tapes_high').split(',') for f in glob.glob(AN + '/' + d + '/*.json'))
ANIMALS = ('COW', 'SHEEP', 'GOOSE')
AGENT = os.environ.get('AGENT', '/mnt/d/kaggle/kaggriculture/dev_vT7.py')


def inv_of(obs):
    pv = obs.get('private') or {}
    d = {k: int(v or 0) for k, v in (pv.get('shed') or {}).items() if k not in ANIMALS and int(v or 0) > 0}
    for inv in (pv.get('inventories') or []):
        for k, v in (inv or {}).items():
            if k not in ANIMALS and int(v or 0) > 0:
                d[k] = d.get(k, 0) + int(v or 0)
    return d


def one(args):
    pool, seed = args
    sys.path.insert(0, AVP.SIM); sys.path.insert(0, AVP.TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(AGENT, 'tl_%d' % (abs(hash(pool)) % 10 ** 8))
    Pj = json.load(open(pool)); Pt = Pj['tape']; sp = int(Pj.get('seat', 0))
    g = kagsim.Game(int(seed)); rec = {}
    sold_late = {}
    for i in range(719):
        o = g.observe(1 - sp)
        if i == 712:
            rec['inv712'] = inv_of(o); rec['px712'] = dict((o.get('market') or {}).get('prices') or {}); rec['money712'] = float(o['farms'][1 - sp]['money'])
        try: A = a.agent(o)
        except Exception: A = dict(AVP.PASS)
        if i >= 712:
            for m in (A.get('market') or []):
                if m and m[0] == 'SELL':
                    sold_late[m[1]] = sold_late.get(m[1], 0) + int(m[2])
        b = Pt[i] if i < len(Pt) else AVP.PASS
        if sp == 0: g.step(b, A)
        else: g.step(A, b)
    o = g.observe(1 - sp)
    rec['inv_end'] = inv_of(o); rec['px_end'] = dict((o.get('market') or {}).get('prices') or {})
    rec['money'] = float(o['farms'][1 - sp]['money']); rec['opp'] = float(o['farms'][sp]['money'])
    rec['sold_late'] = sold_late
    rec['left_value'] = sum(q * float(rec['px_end'].get(k, 0) or 0) for k, q in rec['inv_end'].items())
    rec['left_value712'] = sum(q * float(rec['px712'].get(k, 0) or 0) for k, q in rec['inv712'].items())
    return os.path.basename(pool)[:8], rec


if __name__ == '__main__':
    for kv in sys.argv[1:]:
        k, v = kv.split('=', 1); os.environ[k] = v
    from multiprocessing import Pool
    meta = {p: int(json.load(open(p))['seed']) for p in POOL}
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=20)
    res = P.map(one, [(p, meta[p]) for p in POOL], chunksize=1); P.close(); P.join()
    import collections
    tot_left = collections.Counter(); tot_712 = collections.Counter(); tot_sold = collections.Counter()
    lv = []; lv712 = []; mon = []; wins = 0
    for name, r in res:
        tot_left.update(r['inv_end']); tot_712.update(r['inv712']); tot_sold.update(r['sold_late'])
        lv.append(r['left_value']); lv712.append(r['left_value712']); mon.append(r['money']); wins += r['money'] > r['opp']
    n = len(res)
    print('局数 %d  胜 %d  我方均钱 %.0f' % (n, wins, sum(mon) / n))
    print('终局剩余(仓+手持, 均/局): ' + ', '.join('%s %.1f' % (k, v / n) for k, v in tot_left.most_common()))
    print('step712 库存(均/局): ' + ', '.join('%s %.1f' % (k, v / n) for k, v in tot_712.most_common()))
    print('路线 712-718 自己卖出(均/局): ' + ', '.join('%s %.1f' % (k, v / n) for k, v in tot_sold.most_common()))
    late = [r['money'] - r['money712'] for _, r in res]
    print('剩余按终局价折算 均 %.0f / 局(中位 %.0f, max %.0f);step712 库存按 712 价 均 %.0f;712→终局实收 均 %.0f(中位 %.0f)' % (sum(lv) / n, sorted(lv)[n // 2], max(lv), sum(lv712) / n, sum(late) / n, sorted(late)[n // 2]))
    px = collections.defaultdict(list)
    for name, r in res:
        for k, v in r['px_end'].items(): px[k].append(float(v or 0))
    print('终局价均值: ' + ', '.join('%s %.0f' % (k, sum(v) / len(v)) for k, v in sorted(px.items(), key=lambda kv: -sum(kv[1]) / len(kv[1]))))
    json.dump(dict(res), open('/mnt/d/kaggle/data/reports/vt7_terminal_leftover.json', 'w'))
