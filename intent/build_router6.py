# -*- coding: utf-8 -*-
# 组 vT6 路由表:成员 = 基带 + 拼接闸过关的后半程(分 = 拼接带对池的成绩);每个成员带四个边界的状态键(来自 tape_states.json)。
# 用法: SCORES=<拼接带矩阵.json> [N=200] python intent/build_router6.py <base tape> <out json> <dir or file> [...]
import os, sys, json, glob
IDX = '/mnt/d/kaggle/data/index'
S = json.load(open(IDX + '/tape_states.json'))
N = int(os.environ.get('N', '200'))


def key(name):
    return name[:-5] if name.endswith('.json') else name


def states(name):
    d = S.get(key(name))
    return None if not d else {t: d[t]['tiles_nw'] + '/' + d[t]['farmer'] for t in ('144', '216', '288', '360')}


sc = {}
if os.environ.get('SCORES2'):                      # 兜底分表(K=2 全量), 主分表(K=4 前 400)没有的成员用它
    for r in json.load(open(os.environ['SCORES2'])):
        sc[os.path.basename(r['cand'])] = r['winrate'] * 100.0 + r['diff'] / 1000.0
for r in json.load(open(os.environ['SCORES'])):
    sc[os.path.basename(r['cand'])] = r['winrate'] * 100.0 + r['diff'] / 1000.0
COVER_K = int(os.environ.get('COVER_K', '0'))     # >0:先按第 6 天店序列组合(前两家店)每种保底 COVER_K 条(按分高者), 再按分补满 N(0910 追踪:80 人库 23 局里 13 局无匹配)
base_file, out_path = sys.argv[1], sys.argv[2]
files = []
for a in sys.argv[3:]:
    files += sorted(glob.glob(os.path.join(a, '*.json'))) if os.path.isdir(a) else [a]
bj = json.load(open(base_file))
bs = states(os.path.basename(base_file))
members = [dict(file=os.path.basename(base_file), name=bj.get('name'), seat=bj.get('seat'), day=bj.get('day'), shops=bj.get('shops') or [],
                score=sc.get(os.path.basename(base_file), 0.0), tape=bj['tape'], state=bs)]
cands = []
for f in files:
    b = os.path.basename(f)
    if b == members[0]['file'] or b not in sc:
        continue
    st = states(b)
    if st is None or st['144'] != bs['144']:
        continue
    j = json.load(open(f))
    if len(j.get('tape') or []) < 719:
        continue
    cands.append(dict(file=b, name=j.get('name'), seat=j.get('seat'), day=j.get('day'), shops=j.get('shops') or [], score=sc[b], tape=j['tape'], state=st))
cands.sort(key=lambda m: -m['score'])
if COVER_K > 0:
    quota = {}
    keep = []
    rest = []
    for m in cands:
        k = tuple(s for d, s in m['shops'] if d <= 6)
        if quota.get(k, 0) < COVER_K:
            quota[k] = quota.get(k, 0) + 1
            keep.append(m)
        else:
            rest.append(m)
    members += sorted((keep + rest)[:N], key=lambda m: -m['score'])
else:
    members += cands[:N]
json.dump({'base': 0, 'members': members}, open(out_path, 'w'))
d6 = len({tuple(s for d, s in m['shops'] if d <= 6) for m in members})
print('vT6 路由表:基 %s(score %.1f)+ 后半程 %d(候选 %d, 取前 %d);d6 店序列覆盖 %d 种;216 步状态簇 %d' % (members[0]['name'], members[0]['score'], len(members) - 1, len(cands), N, d6, len({m['state']['216'] for m in members})))
