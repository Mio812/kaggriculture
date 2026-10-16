# -*- coding: utf-8 -*-
# 0927 冲刺模块 2 诊断:顶尖队(评分 ≥ 2800)对局的经济结构 vs Step1009。每席特征:逐 3 日钱、最后三天(d27-29)收入、d26 末仓存、
#   买地日、d9/d15/d21 畜群、PLANT 次数按作物、d27-29 卖单件数按品。数据 = georgymamarin 分片 09g(09-23~26, 本地, 不占下载额度)。
import os, sys, json, csv, collections, multiprocessing as mp
import pyarrow.parquet as pq
GM = '/mnt/d/kaggle/data/gm_episodes/0927'
def feats(args):
    eid, seat, js = args
    J = json.loads(js); ST = J['steps']
    def ob(t): return ST[min(t, len(ST) - 1)][0]['observation']
    f = {'eid': eid, 'seat': seat}
    money = [ob(d * 24)['farms'][seat]['money'] for d in range(30)]; fin = ST[-1][seat].get('reward') or ob(719)['farms'][seat]['money']
    f['money_d'] = money; f['final'] = fin; f['last3'] = fin - money[27]
    pv = (ST[min(26 * 24 + 23, len(ST) - 1)][seat]['observation'].get('private') or {}).get('shed') or {}
    f['shed_d26'] = {k: v for k, v in pv.items() if v}
    land = []; plant = collections.Counter(); sell_end = collections.Counter(); hires = 0
    for t in range(1, len(ST)):
        a = ST[t][seat].get('action') or {}
        for o in a.get('market') or []:
            if not o: continue
            if o[0] == 'BUY_LAND': land.append((t - 1) // 24)
            if o[0] == 'HIRE': hires += 1
            if o[0] == 'SELL' and (t - 1) >= 27 * 24 and len(o) >= 3: sell_end[o[1]] += min(int(o[2]), 500)
        for c in [a.get('farmer') or []] + list(a.get('hands') or []):
            if c and c[0] == 'PLANT' and len(c) > 1: plant[c[1]] += 1
    f['land'] = land; f['plant'] = dict(plant); f['sell_end'] = dict(sell_end); f['hires'] = hires
    for d in (9, 15, 21):
        c = collections.Counter()
        for row in ob(d * 24)['farms'][seat]['tiles']:
            for x in row:
                if isinstance(x, dict) and x.get('animal'): c[x['animal']] += 1
        f['herd_d%d' % d] = dict(c)
    return f
if __name__ == '__main__':
    MINR = float(os.environ.get('MINR', '2800')); N = int(os.environ.get('N', '40'))
    top = {}
    for r in csv.DictReader(open(GM + '/agents.csv', encoding='utf-8')):
        try: rt = float(r['rating_after'] or 0)
        except Exception: continue
        if rt >= MINR: top[(r['episode_id'], r['agent_index'])] = (r['team_id'], rt)
    pf = pq.ParquetFile(GM + '/replays_2026-09g.parquet'); jobs = []
    for gi in range(pf.metadata.num_row_groups):
        ids = pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist()
        want = [i for i in ids if (str(i), '0') in top or (str(i), '1') in top]
        if not want: continue
        tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
        for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
            for s in (0, 1):
                if (str(eid), str(s)) in top: jobs.append((eid, s, js))
        if len(jobs) >= N: break
    jobs = jobs[:N]; print('顶尖席位', len(jobs), '(评分 ≥ %.0f)' % MINR, flush=True)
    with mp.Pool(6, maxtasksperchild=2) as pool: R = pool.map(feats, jobs, chunksize=1)
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_top_econ_%d.json' % int(MINR), 'w'))
    import statistics as st
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
    print('终局钱 中位 %.0f | 最后三天收入 中位 %.0f | d24 钱 中位 %.0f' % (med([r['final'] for r in R]), med([r['last3'] for r in R]), med([r['money_d'][24] for r in R])))
    print('逐 3 日钱中位:', [int(med([r['money_d'][d] for r in R])) for d in range(0, 30, 3)])
    print('第一次买地日中位 / 第二次 / 第三次:', [med([r['land'][i] for r in R if len(r['land']) > i]) for i in range(3)], '| 买地次数分布', collections.Counter(len(r['land']) for r in R))
    agg = collections.Counter()
    for r in R: agg.update(r['plant'])
    print('每局 PLANT 次数均值:', {k: round(v / len(R), 1) for k, v in agg.most_common()})
    agg = collections.Counter()
    for r in R: agg.update(r['shed_d26'])
    print('d26 末仓存均值:', {k: round(v / len(R), 1) for k, v in agg.most_common(10)})
    agg = collections.Counter()
    for r in R: agg.update(r['sell_end'])
    print('d27-29 卖单件数均值:', {k: round(v / len(R), 1) for k, v in agg.most_common(10)})
    for d in (9, 15, 21):
        agg = collections.Counter()
        for r in R: agg.update(r['herd_d%d' % d])
        print('d%d 畜群均值:' % d, {k: round(v / len(R), 1) for k, v in agg.items()})
