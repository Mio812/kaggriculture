# -*- coding: utf-8 -*-
# 通用候选验证:按店序组合给候选路线(可带 +ds = VT7_DEAD_STOCK=1), B = dev_vT7 强制该路线(路线文件 CAND_FILE) vs A = vT7d 旧表, K 种子 × 两席镜像。
#   用法: CAND_FILE=.. SPEC="PIZZA_SHOP|PIZZA_SHOP:21,37,38+ds;BAKERY|BAKERY:37,42" python intent/validate_candidates.py
import os, sys, json, collections, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
OLDF = '/mnt/d/kaggle/data/index/routes_tetsutani.json'; CF = os.environ['CAND_FILE']
SEEDS = json.load(open('/mnt/d/kaggle/data/index/shop_seeds.json')); K = int(os.environ.get('K', '6'))
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
SPEC = {}
for part in os.environ['SPEC'].split(';'):
    pair, cs = part.split(':'); SPEC[pair] = cs.split(',')
_AG = {}


def load(tag, routes_file, force, ds, tb=False):
    if tag in _AG: return _AG[tag]
    import grand_arena as GA
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base); os.environ['ROUTES_FILE'] = routes_file
    if force is not None: os.environ['VT7_FORCE_ROUTE'] = str(force)
    if ds: os.environ['VT7_DEAD_STOCK'] = '1'
    if tb: os.environ['VT7_TOMBLOCK'] = '1'; os.environ['VT7_TB_MIN_PF'] = os.environ.get('TB_PF', '0')
    _AG[tag] = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'vc_%s' % tag); return _AG[tag]


def game(args):
    key, cand, seed, seat = args
    import kagsim
    rid = int(cand.replace('+ds', '').replace('+tb', '')); ds = '+ds' in cand; tb = '+tb' in cand
    A = load('A', OLDF, None, False); B = load('B' + cand, CF, rid, ds, tb)
    g = kagsim.Game(seed)
    for t in range(719):
        oa = g.observe(1 - seat); ob = g.observe(seat)
        a = A.agent(oa); b = B.agent(ob)
        g.step(b, a) if seat == 0 else g.step(a, b)
    f = g.observe(0)['farms']
    return key, cand, seed, seat, float(f[seat]['money']), float(f[1 - seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    jobs = [(key, c, seed, seat) for key, cs in SPEC.items() for c in cs for seed in SEEDS.get(key, [])[:K] for seat in (0, 1)]
    print('%d 局' % len(jobs), flush=True); t0 = time.time()
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=100); res = P.map(game, jobs, chunksize=4); P.close(); P.join(); print('[%.0fs]' % (time.time() - t0))
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for key, c, seed, seat, mb, ma in res: agg[key][c].append((mb - ma, mb))
    for key in SPEC:
        print('%-30s ' % key + ' | '.join('%s: 胜%2d/%d 均差%+6.0f 钱%6.0f' % (c, sum(1 for d, _ in v if d > 0), len(v), sum(d for d, _ in v) / len(v), sum(m for _, m in v) / len(v)) for c, v in agg[key].items()))
