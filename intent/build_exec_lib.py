# -*- coding: utf-8 -*-
# 本体执行带库(0920 夜, USER「先跑 A: 修仪器」):对每条语料续带 rid(216 键可被本体到达), 找 F 个宿主条目(本体在该 (席位, 三店) 下 d9 状态键 = 该带的键),
#   用本体(PKG, thomas 底盘)对反应式对手(OPP)实打并在 216 强制切到 rid, 记录【本体真实执行出的动作】(216 步起)与对手带 ⇒
#   再选 rollout 用执行带代替原始带(保真度 v2: ρ 0.27 → 0.54 神谕对手 / 0.48 活体对手), 对手带同时喂给活体对手库(按三店索引)。
#   用法: PKG=<本体> OPP=<对手> [F=2] [STEP=216] [NPROC=8] [LIMIT=0] python intent/build_exec_lib.py        (逐局落盘 analysis/exec_<step>_<opptag>/, 可续跑)
#         PACK=1 python intent/build_exec_lib.py   → index/exec_lib_<step>_<opptag>.json + analysis/live_exec_<opptag>/(池格式, 给 build_live_opp_lib)
import os, sys, json, glob, random, hashlib, collections, multiprocessing as mp, time
os.environ.setdefault('BASE', ''); os.environ.setdefault('MODE', 'trace'); os.environ.setdefault('DIR', '/tmp')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import h2h_oracle as H
STEP = int(os.environ.get('STEP', '216')); F = int(os.environ.get('F', '2')); NPROC = int(os.environ.get('NPROC', '8')); LIMIT = int(os.environ.get('LIMIT', '0')); PACK = os.environ.get('PACK', '0') == '1'
OTAG = os.path.basename(H.OPP).replace('ext_', '').replace('.py', '').replace('2945', ''); AN = '/mnt/d/kaggle/data/analysis'; IDX = '/mnt/d/kaggle/data/index'
WD = '%s/exec_%d_%s' % (AN, STEP, OTAG); os.makedirs(WD, exist_ok=True); BOOK_WD = '%s/book_%s' % (AN, OTAG) + ('' if STEP == 216 else '_s%d' % STEP)
SHOPS = H.SHOPS; CORPUS = os.environ.get('CORPUS', IDX + '/corpus_lib_0920_d6m.json')


def eseed(eid): return 1500000 + int(hashlib.md5(eid.encode()).hexdigest()[:6], 16) % 400000
def futures(eid, pre, n):
    rng = random.Random(eseed(eid)); return [list(pre) + [rng.choice(SHOPS) for _ in range(8 - len(pre))] for _ in range(n)]


def hosts_by_key():
    hk = collections.defaultdict(list)
    for tf in sorted(glob.glob(BOOK_WD + '/*_trace.json')):
        tr = json.load(open(tf))
        if tr.get('key'): hk[tr['key']].append((tr['eid'], tr['seat'], tr['pre']))
    return hk


def job(args):
    rid, k, eid, seat, pre = args; f = '%s/%d_%d.json' % (WD, rid, k)
    if os.path.exists(f): return f
    sh = futures(eid, pre, k + 1)[k]; r = H.play(eseed(eid), sh, 1 - seat, force={STEP: rid})
    json.dump({'rid': rid, 'k': k, 'host': eid, 'seat': seat, 'shops': sh, 'seed': eseed(eid), 'margin': r['margin'], 'won': r['won'], 'key_at': r.get('key_at'),
               'repicks': [(x['step'], x['from'], x['to']) for x in r['repicks']], 'suffix': r['my_tape'][STEP:], 'opp_tape': r['opp_tape']}, open(f, 'w'))
    return f


if __name__ == '__main__':
    if PACK:
        lib = {'step': STEP, 'opp': OTAG, 'tapes': {}}; live = '%s/live_exec_%s' % (AN, OTAG); os.makedirs(live, exist_ok=True); n = 0
        for f in sorted(glob.glob(WD + '/*.json')):
            x = json.load(open(f)); lib['tapes'].setdefault(str(x['rid']), []).append({'seat': x['seat'], 'lin': {'ahmed50': 'v50', 'ahmed48': 'v48', 'ahmed49': 'v49', 'ahmed53': 'ahmed', 'ahmed52': 'ahmed', 'thomas_v13': 'thomas'}.get(OTAG, OTAG), 'shops': x['shops'], 'margin': x['margin'], 'suffix': x['suffix']})
            rec = {'ep': 'exec_%s_%d_%d' % (OTAG, x['rid'], x['k']), 'seed': x['seed'], 'name': 'exec_' + OTAG, 'seat': 1 - x['seat'], 'bank': 0, 'opp_bank': 0, 'won': int(not x['won']), 'day': '29', 'shops': x['shops'], 'tape': x['opp_tape']}
            json.dump(rec, open('%s/%s_s%d.json' % (live, rec['ep'], rec['seat']), 'w')); n += 1
        out = '%s/exec_lib_%d_%s.json' % (IDX, STEP, OTAG); json.dump(lib, open(out, 'w'), separators=(',', ':'))
        print('执行带库 %s: %d 条带 %d 个变体 (%.1f MB);对手带池 %s %d 局' % (out, len(lib['tapes']), n, os.path.getsize(out) / 1e6, live, n)); sys.exit(0)
    A = H.load_ours(H.PKG); A._corpus_load(); keys = A._R.get('state_keys') or {}
    hk = hosts_by_key(); tasks = []; nocover = 0
    rids = sorted(int(r) for r in keys if (keys[r] or {}).get(str(STEP)))
    for rid in rids:
        key = keys[str(rid)][str(STEP)]; hs = hk.get(key) or []
        if not hs: nocover += 1; continue
        rng = random.Random(rid); hs = hs[:]; rng.shuffle(hs)
        for k in range(F):
            eid, seat, pre = hs[k % len(hs)]; tasks.append((rid, k, eid, seat, pre))
    tasks = [t for t in tasks if not os.path.exists('%s/%d_%d.json' % (WD, t[0], t[1]))]
    if LIMIT: tasks = tasks[:LIMIT]
    print('执行带库 %s @%d: 候选带 %d(无宿主 %d), 待跑 %d, F=%d' % (OTAG, STEP, len(rids), nocover, len(tasks), F), flush=True); t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=4) as pool:
        for i, _ in enumerate(pool.imap_unordered(job, tasks, chunksize=1)):
            if (i + 1) % 200 == 0: print('  %d/%d [%.0fs]' % (i + 1, len(tasks), time.time() - t0), flush=True)
    print('完成 [%.0fs]' % (time.time() - t0))
