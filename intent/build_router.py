# -*- coding: utf-8 -*-
# 组装族内路由表:同一开局族(h144)的成员 + 各自原局开店序列 + 前缀哈希(144/216/288/360)+ 强度分(tape_rank_all 的一级/二级成绩)。
# 用法: python intent/build_router.py <base tape file> <out json> [N 成员上限]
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


base_file, out_path = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 80
rank = {r['file']: r for r in json.load(open(IDX + '/tape_rank_all.json'))}
if os.environ.get('SCORES'):                       # 用更准的矩阵分(全族 × 全池 × 4 种子)覆盖两级排名的分
    for r in json.load(open(os.environ['SCORES'])):
        if r['cand'] in rank:
            rank[r['cand']]['s2'] = (r['winrate'], r['diff'])
base = json.load(open(base_file))
fam = prefix_hash(base['tape'], 144)
members = []
for f in sorted(glob.glob(os.path.join(AN, 'tapes_all', '*.json'))):
    r = rank.get(f)
    if r is None or r.get('h144') != fam:
        continue
    j = json.load(open(f))
    score = (r['s2'][0] if r.get('s2') else r['s1'][0]) * 100.0 + (0.001 * (r['s2'][1] if r.get('s2') else r['s1'][1]))
    members.append(dict(file=os.path.basename(f), name=j.get('name'), seat=j.get('seat'), day=j.get('day'), shops=j.get('shops') or [],
                        score=score, tape=j['tape'],
                        prefix={str(n): prefix_hash(j['tape'], n) for n in (144, 216, 288, 360)}))
members.sort(key=lambda m: -m['score'])
base_name = os.path.basename(base_file)
head = [m for m in members if m['file'] == base_name]
COVER_K = int(os.environ.get('COVER_K', '0'))
COVER_DAYS = tuple(int(x) for x in os.environ.get('COVER_DAYS', '6').split(','))   # 只在早边界保覆盖(d12/d15 的店序列几乎人人唯一, 配额永不生效)     # >0: 按开店序列覆盖选人 —— 每个(边界日, 该日前已开店序列)键最多留 COVER_K 名, 按分高者优先, 剩余名额再按分补满
if COVER_K > 0:
    quota = {}
    keep, rest = [], []
    for m in members:
        if m['file'] == base_name:
            continue
        keys = [(bd, tuple(sh for d, sh in m['shops'] if d <= bd)) for bd in COVER_DAYS]
        if any(quota.get(k, 0) < COVER_K for k in keys):
            for k in keys:
                quota[k] = quota.get(k, 0) + 1
            keep.append(m)
        else:
            rest.append(m)
    picked = (keep + rest)[:N - 1]
    members = head + sorted(picked, key=lambda m: -m['score'])
else:
    members = head + [m for m in members[:N] if m['file'] != base_name]      # 基带强制入表(日更试跑 0909:基带掉出前 80 ⇒ 起点变成别人)
if not head:
    raise SystemExit('基带 %s 不在族内或不在排名表里' % base_name)
base_idx = 0
json.dump({'family': fam, 'base': base_idx, 'members': members}, open(out_path, 'w'))
shop_pat = {}
for m in members:
    key = tuple(s for _d, s in m['shops'][:2])
    shop_pat.setdefault(key, []).append(m['name'])
print('族 %s:成员 %d(取前 %d), 起始 = %s(#%d, score %.1f)' % (fam, len(members), N, members[base_idx]['name'], base_idx, members[base_idx]['score']))
print('前两家店的组合数 %d;每种组合的成员数(前 12):' % len(shop_pat))
for k, v in sorted(shop_pat.items(), key=lambda kv: -len(kv[1]))[:12]:
    print('   %-32s %2d  %s' % ('+'.join(x[:6] for x in k), len(v), ','.join(sorted(set(n[:8] for n in v))[:5])))
sub = {}
for m in members:
    sub.setdefault(m['prefix']['216'], 0)
    sub[m['prefix']['216']] += 1
print('216 步前缀子族数 %d(最大 %d)' % (len(sub), max(sub.values())))
