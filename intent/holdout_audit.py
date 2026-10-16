# -*- coding: utf-8 -*-
# ⛔ 审计 CEM 的「留出集」: allg = [f0s0, f0s1, f1s0, f1s1, ...], search = i%2==0, hold = i%2==1
#    => 每条录带的 seat0 进搜索、seat1 进留出。留出集与搜索集【共用全部对手】。
#    而 ICC(对手) = 0.979, 且 16/34 条录带双席逐美元相同 => 留出根本不是留出。
import os, glob, json, collections
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
A = sorted(glob.glob(OURBAND + '/*.json'))
B = [f for f in sorted(glob.glob(NEWPOOL + '/*.json')) if '765581' not in os.path.basename(f)]
allg = [(f, s) for f in A for s in (0, 1)] + [(f, s) for f in B for s in (0, 1)]
S = [g for i, g in enumerate(allg) if i % 2 == 0]
H = [g for i, g in enumerate(allg) if i % 2 == 1]
ts, th = set(os.path.basename(f) for f, _ in S), set(os.path.basename(f) for f, _ in H)
print('搜索集 %d 局 / 留出集 %d 局' % (len(S), len(H)))
print('搜索集对手 %d 个, 留出集对手 %d 个, 【重叠 %d 个】' % (len(ts), len(th), len(ts & th)))
print('留出集里对手【没在搜索集出现过】的: %d 个' % len(th - ts))
print('=> 留出集席位分布:', collections.Counter(s for _, s in H))
print('=> 搜索集席位分布:', collections.Counter(s for _, s in S))
print()
R = json.load(open('/mnt/d/kaggle/data/index/ruler.json'))
b = R['base_diffs']
d = {}
for (tp, seat, blk), v in zip(R['pool'], b):
    d[(tp, seat)] = v
dup = sum(1 for f, _ in S if abs(d.get((os.path.basename(f), 0), 1) - d.get((os.path.basename(f), 1), 2)) < 1e-9)
print('⛔ 留出集里【与其配对的搜索局逐美元完全相同】的: %d / %d 局' % (dup, len(H)))
print()
print('=' * 78)
print('未被任何搜索/尺子用过的录带(真正干净的对手池)')
print('=' * 78)
used = set(os.path.basename(f) for f in A + B)
cand = collections.defaultdict(list)
for dd in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes*')):
    for f in sorted(glob.glob(dd + '/*.json')):
        bn = os.path.basename(f)
        if bn in used: continue
        cand[json.load(open(f)).get('name')].append(f)
print('可用干净对手 %d 个 / 共 %d 条录带:' % (len(cand), sum(len(v) for v in cand.values())))
for k, v in sorted(cand.items(), key=lambda x: -len(x[1])):
    print('   %-26s %2d 条  %s' % (str(k)[:26], len(v), os.path.basename(os.path.dirname(v[0]))))
