# -*- coding: utf-8 -*-
# 同计划复现路线经济(USER 0914 选 C)的主仪器:41 局活对手池上, 候选与参照路线(vT4_feelB80)同局同种子各打一遍,
#   逐日均值对比:现金 / 各作物格 / 畜群 / 雇工 / 空转步 / 各品卖量;季合计与终局。逐局原始序列存 index/gap_pool_<tag>.json。
# 用法: python intent/exec_gap_pool.py <tag> <agent.py> [ENV=..,..] [ref.py]
import os, sys, json, glob, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
from multiprocessing import Pool
AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
P = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO')
ANI = ('COW', 'SHEEP', 'GOOSE')
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')


def _play(args):
    agent_path, env_json, pool_file, seed = args
    for k, v in json.loads(env_json).items():
        os.environ[k] = v
    import kagsim, grand_arena as GA, strategy_ledger as SL, market_model as MM
    a = GA.load_agent(agent_path, 'gp_%d' % (abs(hash((agent_path, env_json))) % 10 ** 8))
    opp = json.load(open(pool_file)); sp = int(opp.get('seat', 0)); me = 1 - sp
    g = kagsim.Game(int(seed))
    days = []; cur = None
    for i in range(719):
        o = g.observe(me)
        if i % 24 == 0:
            s = SL.day_state(o, me)
            cur = {'money': s['money'], 'crops': s['crops'], 'animals': s['animals'], 'quads': s['quads'], 'hires': 0, 'sell': [0] * 9, 'rev': [0.0] * 9, 'idle': 0, 'acts': 0, 'moves': 0, 'units': 0}
            days.append(cur)
        try:
            A = a.agent(o)
        except Exception:
            A = dict(PASS)
        pv = o.get('private') or {}
        hold = dict(pv.get('shed') or {})
        for inv in (pv.get('inventories') or []):
            for k, v in (inv or {}).items():
                hold[k] = hold.get(k, 0) + (v or 0)
        for m in (A.get('market') or []):
            if not m:
                continue
            op = m[0]; item = m[1] if len(m) > 1 else ''; q = int(m[2]) if len(m) > 2 and str(m[2]).lstrip('-').isdigit() else 1
            if op.startswith('SELL') and item in P:
                q = max(0, min(q, int(hold.get(item, 0) or 0)))
                cur['sell'][P.index(item)] += q
                inv0 = int(((o.get('market') or {}).get('inventory') or {}).get(item, 10000) or 10000)
                rev = 0.0
                for _kq in range(q):                                  # 引擎卖价:逐件按当时库存计价, 成交后库存 +1(地板价不加)
                    px = MM.price(item, inv0); rev += px
                    if px > 1:
                        inv0 += 1
                cur['rev'][P.index(item)] += rev
            elif op == 'HIRE':
                cur['hires'] += 1
        units = [A.get('farmer')] + list(A.get('hands') or [])
        cur['units'] = max(cur['units'], len(units))
        for u in units:
            if not u:
                continue
            if u[0] == 'PASS':
                cur['idle'] += 1
            elif u[0] in MOVES:
                cur['moves'] += 1
            else:
                cur['acts'] += 1
        b = opp['tape'][i] if i < len(opp['tape']) else PASS
        g.step(b, A) if sp == 0 else g.step(A, b)
    f = g.observe(0)['farms']
    return {'days': days, 'me': float(f[me]['money']), 'op': float(f[sp]['money']), 'name': opp.get('name'), 'file': os.path.basename(pool_file)}


def summarize(R1, R2, label1, label2):
    n = len(R1)
    def mean(rs, d, key, idx=None):
        vals = []
        for r in rs:
            x = r['days'][d][key]
            vals.append(x[idx] if idx is not None else x)
        return sum(vals) / float(len(vals))
    print('%s: 终局 %.1fk(对手 %.1fk) 胜 %d/%d | %s: 终局 %.1fk(对手 %.1fk) 胜 %d/%d' % (
        label1, sum(r['me'] for r in R1) / n / 1000, sum(r['op'] for r in R1) / n / 1000, sum(1 for r in R1 if r['me'] > r['op']), n,
        label2, sum(r['me'] for r in R2) / n / 1000, sum(r['op'] for r in R2) / n / 1000, sum(1 for r in R2 if r['me'] > r['op']), n))
    print('%3s | %6s %6s | %5s %5s | %5s %5s | %5s %5s | %5s %5s | %4s %4s | %5s %5s | %s' % ('day', '候选$k', '参照$k', '莓', '莓', '麦', '麦', '瓜', '瓜', '畜', '畜', '雇', '雇', '空转', '空转', '当日卖 候选 / 参照(均值)'))
    for d in range(30):
        s1 = ' '.join('%s%.0f' % (P[j][:2], mean(R1, d, 'sell', j)) for j in range(9) if mean(R1, d, 'sell', j) >= 0.5)
        s2 = ' '.join('%s%.0f' % (P[j][:2], mean(R2, d, 'sell', j)) for j in range(9) if mean(R2, d, 'sell', j) >= 0.5)
        print('%3d | %6.1f %6.1f | %5.1f %5.1f | %5.1f %5.1f | %5.1f %5.1f | %5.1f %5.1f | %4.1f %4.1f | %5.0f %5.0f | %s / %s' % (
            d, mean(R1, d, 'money') / 1000, mean(R2, d, 'money') / 1000,
            mean(R1, d, 'crops', 1), mean(R2, d, 'crops', 1), mean(R1, d, 'crops', 0), mean(R2, d, 'crops', 0), mean(R1, d, 'crops', 2), mean(R2, d, 'crops', 2),
            sum(mean(R1, d, 'animals', k) for k in range(3)), sum(mean(R2, d, 'animals', k) for k in range(3)), mean(R1, d, 'hires'), mean(R2, d, 'hires'),
            mean(R1, d, 'idle'), mean(R2, d, 'idle'), s1, s2))
    t1 = [sum(r['days'][d]['sell'][j] for r in R1 for d in range(30)) / n for j in range(9)]
    t2 = [sum(r['days'][d]['sell'][j] for r in R2 for d in range(30)) / n for j in range(9)]
    print('季均卖量 候选 / 参照:', ' '.join('%s %.0f/%.0f' % (P[j][:4], t1[j], t2[j]) for j in range(9)))
    if 'rev' in R1[0]['days'][0] and 'rev' in R2[0]['days'][0]:
        v1 = [sum(r['days'][d]['rev'][j] for r in R1 for d in range(30)) / n for j in range(9)]
        v2 = [sum(r['days'][d]['rev'][j] for r in R2 for d in range(30)) / n for j in range(9)]
        print('季均收入k 候选 / 参照:', ' '.join('%s %.1f/%.1f' % (P[j][:4], v1[j] / 1000, v2[j] / 1000) for j in range(9)), '| 合计 %.1f/%.1f' % (sum(v1) / 1000, sum(v2) / 1000))
        print('均价 候选 / 参照:', ' '.join('%s %.0f/%.0f' % (P[j][:4], v1[j] / max(1, t1[j]), v2[j] / max(1, t2[j])) for j in range(9)))
    i1 = sum(r['days'][d]['idle'] for r in R1 for d in range(30)) / n; i2 = sum(r['days'][d]['idle'] for r in R2 for d in range(30)) / n
    a1 = sum(r['days'][d]['acts'] for r in R1 for d in range(30)) / n; a2 = sum(r['days'][d]['acts'] for r in R2 for d in range(30)) / n
    print('季均 动作/空转:候选 %.0f/%.0f  参照 %.0f/%.0f' % (a1, i1, a2, i2))


if __name__ == '__main__':
    tag, ag = sys.argv[1], sys.argv[2]
    env = {}
    for kv in (sys.argv[3] if len(sys.argv) > 3 else '').split(','):
        if '=' in kv:
            k, v = kv.split('=', 1); env[k] = v
    ref = sys.argv[4] if len(sys.argv) > 4 else '/home/mio/kaggriculture/dev/vT4_feelB80.py'
    pool = sorted(f for d in ('ladder_opp_tapes_mine', 'ladder_opp_tapes_high') for f in glob.glob(AN + '/' + d + '/*.json'))
    metas = [json.load(open(p)) for p in pool]
    jobs1 = [(ag, json.dumps(env), p, int(m['seed'])) for p, m in zip(pool, metas)]
    jobs2 = [(ref, '{}', p, int(m['seed'])) for p, m in zip(pool, metas)]
    t0 = time.time()
    cache = IDX + '/gap_pool_ref_feelB80.json'
    if os.path.exists(cache):
        R2 = json.load(open(cache))
    else:
        with Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=10) as Pl:
            R2 = Pl.map(_play, jobs2, chunksize=1)
        json.dump(R2, open(cache, 'w'))
    with Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=10) as Pl:
        R1 = Pl.map(_play, jobs1, chunksize=1)
    json.dump(R1, open(IDX + '/gap_pool_%s.json' % tag, 'w'))
    print('[%.0fs] %d 局' % (time.time() - t0, len(pool)))
    summarize(R1, R2, os.path.basename(ag) + ':' + tag, 'vT4_feelB80')
