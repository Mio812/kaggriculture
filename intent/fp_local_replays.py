# -*- coding: utf-8 -*-
# 0927 本地回放指纹:对指定回放文件, 找出对手席位, 用候选底盘逐步复现对手动作(喂真实观测, 动作取 steps[t+1]),
#   报 144 步起市场 / 单位一致率与首个不一致步;判断对手是 Step1009 克隆 / 改版 / 其他血统。
#   用法: python intent/fp_local_replays.py <sub>:<ep>[,<ep>] ...
import os, sys, json, importlib.util, multiprocessing as mp
DEV = '/home/mio/kaggriculture/dev'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CANDS = ['ext_tetsutani_step1009_0927.py', 'ext_tetsutani_dpts_0925old.py', 'ext_guru_v4_0926.py', 'ext_arsgorynich_herdsafe_v3_0925.py', 'ext_leoprovorov_ftf_v2_0927.py',
         'ext_haideptry_the_2965_master_hybrid_engine.py', 'ext_flexonafft_kaggriculture_multi_route_farming_agent.py', 'ext_lynn_idle_v59_0927.py', 'ext_harvest_ledger_v74_0927.py',
         'ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py']
def norm(a):
    a = a or PASS
    return ([str(x) for x in (a.get('farmer') or ['PASS'])], [[str(y) for y in h] for h in (a.get('hands') or [])], [[str(y) for y in o] for o in (a.get('market') or []) if o])
def job(args):
    sub, ep, fn = args
    J = json.load(open('/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, ep))); ST = J['steps']
    rows = {str(r['ep']): r for r in json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))}
    r = rows[str(ep)]; rw = [ST[-1][s].get('reward') for s in (0, 1)]
    me = 0 if abs((rw[0] or 0) - r['my_reward']) < 1 else 1; seat = 1 - me
    obs = []
    for t in range(719):
        o = json.loads(json.dumps(ST[t][seat]['observation'] if 'farms' in ST[t][seat]['observation'] else ST[t][0]['observation'])); o['step'] = t; o['player'] = seat
        o['private'] = ST[t][seat]['observation'].get('private') or o.get('private'); obs.append(o)
    act = [norm(ST[t + 1][seat].get('action') if t + 1 < len(ST) else None) for t in range(719)]
    try:
        spec = importlib.util.spec_from_file_location('c_%s_%s' % (ep, fn[:10]), os.path.join(DEV, fn)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    except Exception as e: return sub, ep, fn, None
    n = okm = oku = 0; first = None; firstm = None
    for t in range(719):
        try: p = norm(m.agent(json.loads(json.dumps(obs[t])), None))
        except Exception: p = norm(None)
        em = p[2] == act[t][2]; eu = p[0] == act[t][0] and p[1] == act[t][1]
        if t >= 144: n += 1; okm += em; oku += eu
        if not eu and first is None: first = t
        if not em and firstm is None: firstm = t
        if t == 240 and n and okm / n < 0.7 and oku / n < 0.7: break
    return sub, ep, fn, (round(okm / max(1, n), 3), round(oku / max(1, n), 3), first, firstm, r['opp_team'], int(r['my_reward'] - r['opp_reward']))
if __name__ == '__main__':
    jobs = [(a.split(':')[0], ep, fn) for a in sys.argv[1:] for ep in a.split(':')[1].split(',') for fn in CANDS]
    with mp.Pool(int(os.environ.get('NPROC', '6')), maxtasksperchild=1) as pool: R = pool.map(job, jobs, chunksize=1)
    by = {}
    for sub, ep, fn, res in R: by.setdefault((sub, ep), []).append((fn, res))
    for (sub, ep), L in by.items():
        L = [x for x in L if x[1]]; info = L[0][1] if L else None
        best = sorted(L, key=lambda x: -(x[1][0] + x[1][1]))[:3]
        print('局 %s(%s 负 %+d, 对手队 %s):' % (ep, {'56602429': 'h44', '56604068': 'h47', '56597203': 'h41c'}.get(sub, sub), info[5] if info else 0, info[4] if info else '?'))
        for fn, (m_, u_, f_, fm_, *_r) in best: print('     %-44s 市场 %3.0f%% 单位 %3.0f%% | 首个单位不同步 %s 首个市场不同步 %s' % (fn.replace('ext_', '')[:44], 100 * m_, 100 * u_, f_, fm_))
