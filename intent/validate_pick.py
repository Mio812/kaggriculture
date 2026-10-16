# -*- coding: utf-8 -*-
# 用 kagsim 验证「最佳应对路线表」:对每个改选的店序组合, 取该组合的种子, 镜像局 A = vT7d(旧表) vs B = vT7d(强制新路线), 两席各跑, 报 B 的胜场与均差。
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
R = json.load(open(os.environ['ROUTES_FILE'])); OLD = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
NEW = json.load(open('/mnt/d/kaggle/data/index/route_table_pick.json'))['table']
SEEDS = json.load(open('/mnt/d/kaggle/data/index/shop_seeds.json'))
K = int(os.environ.get('K', '6')); ONLY = os.environ.get('ONLY', 'YARN_STORE')
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
def load(force):
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base)
    if force is not None: os.environ['VT7_FORCE_ROUTE'] = str(force)
    return GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'vp%s' % force)
A = load(None); cache = {}
tot_w = tot_n = 0; tot_d = 0.0
for key, new in NEW.items():
    s1, s2 = key.split('|'); old = OLD.get((s1, s2), 0)
    if new == old or (ONLY and ONLY not in key): continue
    seeds = SEEDS.get(key, [])[:K]
    if not seeds: print('%-32s 无种子' % key); continue
    B = cache.get(new) or cache.setdefault(new, load(new))
    w = 0; d = []
    for seed in seeds:
        for seat in (0, 1):
            g = kagsim.Game(seed)
            for t in range(719):
                oa = g.observe(1 - seat); ob = g.observe(seat)
                a = A.agent(oa); b = B.agent(ob)
                g.step(b, a) if seat == 0 else g.step(a, b)
            f = g.observe(0)['farms']; mb = f[seat]['money']; ma = f[1 - seat]['money']
            w += mb > ma; d.append(mb - ma)
    n = len(d); tot_w += w; tot_n += n; tot_d += sum(d)
    print('%-32s 旧 %2d → 新 %2d : B 胜 %2d/%2d 均差 %+7.0f (min %+7.0f max %+7.0f)' % (key, old, new, w, n, sum(d) / n, min(d), max(d)))
print('合计 B 胜 %d/%d 均差 %+.0f' % (tot_w, tot_n, tot_d / max(1, tot_n)))
