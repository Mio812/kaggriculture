# -*- coding: utf-8 -*-
# 从目录里的录带直接组路由表(不经 tape_rank_all):成员 = 与基带同 h144 族的带;分 = SCORES 矩阵(cand → winrate/diff);基 = 分最高者或指定文件。
# 用法: SCORES=<matrix.json> [BASE=<file>] python intent/build_router_dir.py <out.json> <dir or file> [...]
import os, sys, json, glob, hashlib


def prefix_hash(tape, n):
    h = hashlib.md5()
    for a in tape[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode())
        h.update(b';')
    return h.hexdigest()[:16]


out_path = sys.argv[1]
files = []
for a in sys.argv[2:]:
    files += sorted(glob.glob(os.path.join(a, '*.json'))) if os.path.isdir(a) else [a]
sc = {r['cand']: (r['winrate'], r['diff']) for r in json.load(open(os.environ['SCORES']))}
sc.update({os.path.basename(k): v for k, v in list(sc.items())})
members = []
for f in files:
    j = json.load(open(f))
    if len(j.get('tape') or []) < 719:
        continue
    w, d = sc.get(f) or sc.get(os.path.basename(f)) or (0.0, 0.0)
    members.append(dict(file=os.path.basename(f), name=j.get('name'), seat=j.get('seat'), day=j.get('day'), shops=j.get('shops') or [], score=w * 100.0 + d / 1000.0,
                        tape=j['tape'], prefix={str(n): prefix_hash(j['tape'], n) for n in (144, 216, 288, 360)}))
members.sort(key=lambda m: -m['score'])
base_name = os.path.basename(os.environ.get('BASE', members[0]['file']))
base = next(m for m in members if m['file'] == base_name)
fam = base['prefix']['144']
members = [base] + [m for m in members if m['file'] != base_name and m['prefix']['144'] == fam]
json.dump({'family': fam, 'base': 0, 'members': members}, open(out_path, 'w'))
print('族 %s:成员 %d, 基 = %s(%s, score %.1f);216 前缀子族 %d' % (fam, len(members), base['name'], base_name[:20], base['score'], len({m['prefix']['216'] for m in members})))
