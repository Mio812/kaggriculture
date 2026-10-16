# -*- coding: utf-8 -*-
# 0927 USER「队友提交过的那些公开模型呢」:在 georgymamarin 分片(09-23~26)里找队友各提交的对局, 取其一侧动作:开局签名(第 0 步市场单)+ 候选底盘逐步复现一致率。
import os, sys, json, csv, collections, importlib.util, multiprocessing as mp
import pyarrow.parquet as pq
GM = '/mnt/d/kaggle/data/gm_episodes/0927'; DEV = '/home/mio/kaggriculture/dev'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
SUBS = {'56544199': 'v67_goose_guard', '56555086': 'v70_cow_4th_fixed', '56578615': 'v77_wheat_pump', '56514983': 'v59_subecon', '56508234': 'v58', '56491411': 'v57_frontrun', '56479804': 'v56_routepred', '56417473': 'sub(3)'}
CANDS = ['ext_tetsutani_step1009_0927.py', 'ext_tetsutani_dpts_0925old.py', 'ext_guru_v4_0926.py', 'ext_arsgorynich_herdsafe_v3_0925.py', 'ext_haideptry_the_2965_master_hybrid_engine.py',
         'ext_flexonafft_kaggriculture_multi_route_farming_agent.py', 'ext_harvest_ledger_v74_0927.py', 'ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py', 'ext_thomas_v13.py', 'ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py']
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
def fp(args):
    tag, eid, seat, js = args
    J = json.loads(js); ST = J['steps']; out = []
    obs = []
    for t in range(719):
        o = json.loads(json.dumps(ST[t][seat]['observation'] if 'farms' in ST[t][seat]['observation'] else ST[t][0]['observation'])); o['step'] = t; o['player'] = seat
        o['private'] = ST[t][seat]['observation'].get('private') or o.get('private'); obs.append(o)
    act = [norm(ST[t + 1][seat].get('action') if t + 1 < len(ST) else None) for t in range(719)]
    for fn in CANDS:
        try:
            s = importlib.util.spec_from_file_location('c%s' % abs(hash((eid, fn))), os.path.join(DEV, fn)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
        except Exception: continue
        n = okm = oku = 0
        for t in range(719):
            try: p = norm(m.agent(json.loads(json.dumps(obs[t])), None))
            except Exception: p = norm(None)
            if t >= 144: n += 1; okm += p[2] == act[t][2]; oku += (p[0] == act[t][0] and p[1] == act[t][1])
            if t == 220 and n and okm / n < 0.6 and oku / n < 0.6: break
        out.append((fn.replace('ext_', '')[:30], round(okm / max(1, n), 2), round(oku / max(1, n), 2)))
    fin = [ST[-1][s].get('reward') for s in (0, 1)]
    return tag, eid, json.dumps(ST[1][seat].get('action', {}).get('market'))[:100], fin[seat], fin[1 - seat], sorted(out, key=lambda x: -(x[1] + x[2]))[:2]
if __name__ == '__main__':
    eps = collections.defaultdict(list)
    for r in csv.DictReader(open(GM + '/agents.csv', encoding='utf-8')):
        if r['submission_id'] in SUBS: eps[r['submission_id']].append((int(r['episode_id']), int(r['agent_index'])))
    pf = pq.ParquetFile(GM + '/replays_2026-09g.parquet'); have = {}
    for gi in range(pf.metadata.num_row_groups):
        for i in pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist(): have[i] = gi
    pick = {}
    for sid, L in eps.items():
        L = [x for x in sorted(L, reverse=True) if x[0] in have][:2]
        for eid, seat in L: pick[eid] = (SUBS[sid], seat)
    print('队友提交在数据集里的局数:', {SUBS[k]: len(v) for k, v in eps.items()}, '| 有回放可复现:', collections.Counter(v[0] for v in pick.values()))
    jobs = []
    for gi in sorted({have[e] for e in pick}):
        tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
        for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
            if eid in pick: jobs.append((pick[eid][0], eid, pick[eid][1], js))
    with mp.Pool(6, maxtasksperchild=1) as pool: R = pool.map(fp, jobs, chunksize=1)
    for tag, eid, open0, fm, fo, best in sorted(R):
        print('%-18s 局 %s 钱 %.0f vs %.0f | 第 0 步单 %s | 最像: %s' % (tag, eid, fm or 0, fo or 0, open0, best))
