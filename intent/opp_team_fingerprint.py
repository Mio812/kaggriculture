# -*- coding: utf-8 -*-
# 0927 2400+ 对手指纹:给定一批队伍 id(h41c 天梯 2400+ 对手), 在 georgymamarin 最新分片里取每队最近 ≤2 局(有回放),
#   用候选底盘逐步复现该队一侧动作(喂其真实观测, 动作取 steps[t+1]), 报最佳匹配底盘、首个不一致步与 144 步起一致率。
#   用法: TEAMS=16741131,16730076,... python intent/opp_team_fingerprint.py
import os, sys, json, csv, importlib.util, multiprocessing as mp, collections
import pyarrow.parquet as pq
GM = '/mnt/d/kaggle/data/gm_episodes/0927'; DEV = '/home/mio/kaggriculture/dev'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CANDS = ['ext_tetsutani_step1009_0927.py', 'ext_tetsutani_dpts_0925old.py', 'ext_guru_v4_0926.py', 'ext_haideptry_the_2965_master_hybrid_engine.py', 'ext_arsgorynich_herdsafe_v3_0925.py']
TEAMS = [int(x) for x in os.environ['TEAMS'].split(',') if x]
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
def fp(args):
    team, eid, seat, js = args
    J = json.loads(js); ST = J['steps']; res = []
    obs = []
    for t in range(719):
        o = json.loads(json.dumps(ST[t][seat]['observation'] if 'farms' in ST[t][seat]['observation'] else ST[t][0]['observation'])); o['step'] = t; o['player'] = seat
        o.setdefault('day', t // 24); o.setdefault('hour', t % 24); o['private'] = ST[t][seat]['observation'].get('private') or o.get('private'); obs.append(o)
    act = [norm(ST[t + 1][seat].get('action') if t + 1 < len(ST) else None) for t in range(719)]
    for i, fn in enumerate(CANDS):
        try:
            spec = importlib.util.spec_from_file_location('c%d_%d' % (i, eid), os.path.join(DEV, fn)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        except Exception as e:
            res.append((fn, -1, -1, None)); continue
        n = okm = oku = 0; first = None
        for t in range(719):
            try: p = norm(m.agent(json.loads(json.dumps(obs[t])), None))
            except Exception: p = norm(None)
            em = p[2] == act[t][2]; eu = p[0] == act[t][0] and p[1] == act[t][1]
            if t >= 144: n += 1; okm += em; oku += eu
            if not (em and eu) and first is None: first = t
            if t == 200 and n and (okm / n < 0.8 and oku / n < 0.8): break
        res.append((fn, round(okm / max(1, n), 3), round(oku / max(1, n), 3), first))
    return team, eid, res
if __name__ == '__main__':
    eps = {}
    for r in csv.DictReader(open(GM + '/episodes.csv', encoding='utf-8')):
        if r['type'] != 'EPISODE_TYPE_PUBLIC': continue
        for s in (0, 1):
            try: tm = int(r['team_%d' % s])
            except Exception: continue
            if tm in TEAMS: eps.setdefault(tm, []).append((r['end_time'] or '', int(r['episode_id']), s, r['rating_%d' % s]))
    pf = pq.ParquetFile(GM + '/replays_2026-09g.parquet'); have = set()
    for gi in range(pf.metadata.num_row_groups): have.update(pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist())
    pick = {}
    for tm, L in eps.items():
        L = sorted([x for x in L if x[1] in have], reverse=True)[:2]
        for end, eid, s, rt in L: pick[eid] = (tm, s, end, rt)
    print('队伍 %d 支, 在 09g 有回放的队 %d 支, 取局 %d' % (len(TEAMS), len({v[0] for v in pick.values()}), len(pick)))
    jobs = []
    for gi in range(pf.metadata.num_row_groups):
        ids = pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist()
        if not any(i in pick for i in ids): continue
        tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
        for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
            if eid in pick: jobs.append((pick[eid][0], eid, pick[eid][1], js))
    with mp.Pool(8, maxtasksperchild=1) as pool: R = pool.map(fp, jobs, chunksize=1)
    for team, eid, res in sorted(R):
        best = sorted([x for x in res if x[1] >= 0], key=lambda x: -(x[1] + x[2]))[:2]
        print('队 %d 局 %d(%s, 当时分 %s)| 最佳: %s' % (team, eid, pick[eid][2][:16], pick[eid][3],
              ' ; '.join('%s 市场 %.0f%% 单位 %.0f%% 首差 %s' % (b[0].replace('ext_', '')[:26], 100 * b[1], 100 * b[2], b[3]) for b in best)))
