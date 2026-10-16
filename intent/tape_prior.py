# -*- coding: utf-8 -*-
# 带级先验(0920 晚):从 book 构建的强制续跑(同状态下各候选对反应式对手的真实差额)汇总每条续带的 出场数/均差/胜率 ⇒ 「哪些续带对前沿本体普遍强」。
#   用途: ①book_build 的候选来源(PRIOR=: 基线 + rollout 序 top-(N-2) + 先验 top-2)②未覆盖条目的弱回退。
#   用法: WD=analysis/book_thomas[,analysis/book_ahmed50] OUT=index/tape_prior_thomas.json python intent/tape_prior.py
import os, json, glob, collections
WDS = os.environ.get('WD', '/mnt/d/kaggle/data/analysis/book_thomas').split(','); OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/index/tape_prior_thomas.json')
runs = collections.defaultdict(list)
for wd in WDS:
    for f in glob.glob(wd + '/*_f[0-9]_*.json'):
        x = json.load(open(f)); runs[int(x['rid'])].append(x['margin'])
prior = {str(rid): {'n': len(v), 'mean': sum(v) / len(v), 'wr': sum(1 for m in v if m > 0) / len(v)} for rid, v in runs.items()}
json.dump(prior, open(OUT, 'w'))
top = sorted([(rid, p) for rid, p in prior.items() if p['n'] >= 10], key=lambda kv: (-kv[1]['wr'], -kv[1]['mean']))[:10]
print('%d 条带, %d 局 → %s;n≥10 胜率 top: %s' % (len(prior), sum(p['n'] for p in prior.values()), OUT, [(r, round(p['wr'], 2), int(p['mean']), p['n']) for r, p in top]))
