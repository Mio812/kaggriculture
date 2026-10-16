# -*- coding: utf-8 -*-
# 扫种子 → d6 前两店组合(镜像局:双方都是 vT7d 表路线;开店抽签与双方农田共用 rng, 所以按镜像局跑)。输出 index/shop_seeds.json: "s1|s2" -> [seeds]
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
os.environ.update({'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'})
A = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'sa'); B = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'sb')
n = int(os.environ.get('N', '1500')); out = collections.defaultdict(list)
for i in range(n):
    seed = 2100003 + 7919 * i
    g = kagsim.Game(seed)
    for t in range(145):
        g.step(A.agent(g.observe(0)), B.agent(g.observe(1)))
    shops = list(g.observe(0)['town']['unlocked_shops'])[:2]
    out['|'.join(shops)].append(seed)
json.dump(out, open('/mnt/d/kaggle/data/index/shop_seeds.json', 'w'))
print({k: len(v) for k, v in sorted(out.items())})
