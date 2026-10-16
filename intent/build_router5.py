# -*- coding: utf-8 -*-
# 组装 vT5 路由表:族内前 N 名成员 + 各成员对池里每个对手的战绩(来自全族矩阵)+ 池对手在各边界的画像。
# 用法: python intent/build_router5.py <base tape> <matrix json> <out json> [N] [POOL_FILTER: top100|elite|all]
#   POOL_FILTER 用来做留出评测:表里只放 top100 的对手战绩, 就能在 elite 上做 held-out。
import os, sys, json, glob, hashlib
IDX = '/mnt/d/kaggle/data/index'
AN = '/mnt/d/kaggle/data/analysis'


def prefix_hash(tape, n):
    h = hashlib.md5()
    for a in tape[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode())
        h.update(b';')
    return h.hexdigest()[:16]


base_file, matrix_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 80
flt = sys.argv[5] if len(sys.argv) > 5 else 'all'
M = {os.path.basename(r['cand']): r for r in json.load(open(matrix_path))}
profiles = json.load(open(IDX + '/pool_profiles.json'))
pool_dir = {}
for d in ('ladder_opp_tapes_top100', 'ladder_opp_tapes_elite'):
    for f in glob.glob(os.path.join(AN, d, '*.json')):
        pool_dir[os.path.basename(f)] = d
allowed = {n for n, d in pool_dir.items() if flt == 'all' or (flt == 'top100' and d.endswith('top100')) or (flt == 'elite' and d.endswith('elite'))}
base = json.load(open(base_file))
fam = prefix_hash(base['tape'], 144)
members = []
for name, r in M.items():
    f = os.path.join(AN, 'tapes_all', name)
    if not os.path.exists(f):
        continue
    j = json.load(open(f))
    if prefix_hash(j['tape'], 144) != fam:
        continue
    per = {p: [w, d] for p, w, d in r['per'] if p in allowed}
    score = r['winrate'] * 100.0 + r['diff'] / 1000.0
    members.append(dict(file=name, name=j.get('name'), seat=j.get('seat'), day=j.get('day'), shops=j.get('shops') or [], score=score,
                        tape=j['tape'], prefix={str(n): prefix_hash(j['tape'], n) for n in (144, 216, 288, 360)}, per=per))
members.sort(key=lambda m: -m['score'])
members = members[:N]
base_idx = next((i for i, m in enumerate(members) if m['file'] == os.path.basename(base_file)), 0)
pool = {n: p for n, p in profiles.items() if n in allowed}
json.dump({'family': fam, 'base': base_idx, 'K': int(os.environ.get('MK', '4')), 'members': members, 'pool': pool}, open(out_path, 'w'))
print('族 %s:成员 %d, 起点 %s(#%d), 池对手 %d(%s)' % (fam, len(members), members[base_idx]['name'], base_idx, len(pool), flt))
