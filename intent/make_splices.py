# -*- coding: utf-8 -*-
# 为 vT6 造拼接带:基带开局(0..T-1)+ 候选后半程(T..718), 候选 = 状态索引里 T 步 tiles_nw/farmer 与基带相同的全部录带(任何族)。
# 用法: T=144 python intent/make_splices.py <base tape> <out dir> <dir or file> [...]   → 每条拼接带与候选同名落到 out dir;打印候选数。
import os, sys, json, glob
IDX = '/mnt/d/kaggle/data/index'
T = int(os.environ.get('T', '144'))
base_file, out_dir = sys.argv[1], sys.argv[2]
os.makedirs(out_dir, exist_ok=True)
S = json.load(open(IDX + '/tape_states.json'))


def key(name):
    return name[:-5] if name.endswith('.json') else name


def st(name, t):
    d = S.get(key(name))
    return None if not d else d[str(t)]['tiles_nw'] + '/' + d[str(t)]['farmer']


base = json.load(open(base_file))
bk = st(os.path.basename(base_file), T)
if bk is None:
    raise SystemExit('基带 %s 不在状态索引里' % base_file)
files = []
for a in sys.argv[3:]:
    files += sorted(glob.glob(os.path.join(a, '*.json'))) if os.path.isdir(a) else [a]
n = 0
miss = 0
skip = 0
for f in files:
    k = st(os.path.basename(f), T)
    if k is None:
        miss += 1
        continue
    if k != bk:
        skip += 1
        continue
    j = json.load(open(f))
    if len(j.get('tape') or []) < 719:
        continue
    out = os.path.join(out_dir, os.path.basename(f))
    if not os.path.exists(out):
        json.dump({'ep': j.get('ep'), 'seed': None, 'name': j.get('name'), 'seat': j.get('seat'), 'day': j.get('day'), 'shops': j.get('shops') or [],
                   'splice_from': os.path.basename(base_file), 'T': T, 'tape': base['tape'][:T] + j['tape'][T:]}, open(out, 'w'))
    n += 1
print('T=%d 基带状态 %s:候选 %d 条(状态一致), 状态不一致跳过 %d, 无索引 %d → %s' % (T, bk, n, skip, miss, out_dir))
