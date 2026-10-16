# -*- coding: utf-8 -*-
# 录带状态索引(vT6 状态键路由的地基):对每份回放的两席, 记录 144/216/288/360 步(各日 h0)的农场状态哈希:
#   tiles(整张格子: kind/crop/planted_day/placed_day/yield/fert/unwatered/watered/lifespan)· farmer 位置 · shed · seeds · money · 已解锁象限。
# 0910 发现:整个公开路线血统在 144 步的 tiles 完全相同(9 个动作前缀族), 差别只在 shed/seeds/money ⇒ 跨族按状态拼接可行(S1/S2 实验)。
# 输出 /mnt/d/kaggle/data/index/tape_states.json:{"<ep>_s<seat>": {"144": {...}, ...}, ...};增量(已有的键跳过)。
import os, sys, json, glob, hashlib, time
DAILY = '/mnt/d/kaggle/data/daily'
IDX = '/mnt/d/kaggle/data/index'
BOUNDS = (144, 216, 288, 360)


def cell(x, nw=False):
    if x is None:
        return None
    if not isinstance(x, dict):
        return (str(x),)
    k = x.get('kind')
    if k == 'WEED':
        return None if nw else ('WEED',)          # 杂草随机生成(weedSpawnChance 0.005), nw 版把它当空地, 免得一棵草挡住全部切带
    return (k, x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'),
            x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))


def h(x):
    return hashlib.md5(json.dumps(x, sort_keys=True).encode()).hexdigest()[:10]


def farm_state(obs, seat):
    f = obs['farms'][seat]
    pv = obs.get('private') or {}
    return {'tiles': h([[cell(x) for x in row] for row in f['tiles']]), 'tiles_nw': h([[cell(x, True) for x in row] for row in f['tiles']]), 'farmer': h(f['farmer']),
            'shed': h(pv.get('shed')), 'seeds': h(pv.get('seeds')), 'money': f['money'], 'quads': h(f.get('unlocked_quadrants'))}


def one(path):
    try:
        j = json.load(open(path))
        st = j['steps']
        if len(st) < 361:
            return {}
        ep = j.get('info', {}).get('EpisodeId') or os.path.basename(path).split('.')[0]
        out = {}
        for seat in (0, 1):
            d = {}
            for t in BOUNDS:
                o = st[t][seat].get('observation')
                if not o:
                    break
                d[str(t)] = farm_state(o, seat)
            if len(d) == len(BOUNDS):
                out['%s_s%d' % (ep, seat)] = d
        return out
    except Exception as e:
        return {}


if __name__ == '__main__':
    from multiprocessing import Pool
    t0 = time.time()
    files = sorted(glob.glob(DAILY + '/*.json')) + sorted(glob.glob('/mnt/d/kaggle/data/ladder_*/1*.json'))
    path = IDX + '/tape_states.json'
    S = json.load(open(path)) if os.path.exists(path) else {}
    done_eps = {k.rsplit('_s', 1)[0] for k in S}
    todo = [f for f in files if (os.path.basename(f).split('.')[0] not in done_eps)]
    print('回放 %d 份, 待索引 %d' % (len(files), len(todo)), flush=True)
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=20)
    n = 0
    for r in P.imap_unordered(one, todo, chunksize=4):
        S.update(r); n += 1
        if n % 400 == 0:
            print('  %d/%d [%.0fs]' % (n, len(todo), time.time() - t0), flush=True)
            json.dump(S, open(path, 'w'))
    P.close(); P.join()
    json.dump(S, open(path, 'w'))
    import collections
    c = collections.Counter(v['144']['tiles_nw'] + '/' + v['144']['farmer'] for v in S.values())
    print('索引 %d 席位 [%.0fs];144 步 tiles/farmer 最大簇: %s' % (len(S), time.time() - t0, c.most_common(4)))
