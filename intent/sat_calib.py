# -*- coding: utf-8 -*-
# 卫星农场校准:对若干种子 × 选项(作物@开块日, 强制承诺), 镜像 B=vT7d+SAT(强制) vs A=vT7d(旧路线), 记 (选项, 店序, 投影净收益(两种投影), 实际增益 = B 钱 − 无卫星 B 钱)。
#   实际增益用「同 seed 同席 B 有/无卫星」的钱差(对手都是 A), 不受席位对称影响。用法: NSEEDS=40 python intent/sat_calib.py
import os, sys, json, collections, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
ROUTES_FILE = '/mnt/d/kaggle/data/index/routes_tetsutani.json'
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1', 'VT7_DEAD_STOCK': '1'}
OPTIONS = os.environ.get('OPTIONS', 'TOMATO@18,STRAWBERRY@14,STRAWBERRY@16,CARROT@18,TOMATO@14').split(',')
_AG = {}


def load(tag, extra):
    if tag in _AG: return _AG[tag]
    import grand_arena as GA
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base); os.environ['ROUTES_FILE'] = ROUTES_FILE; os.environ.update(extra)
    _AG[tag] = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'sc_' + tag); return _AG[tag]


def game(args):
    seed, opt, seat = args
    import kagsim
    A = load('A', {})
    B = load('B' + opt, {'VT7_SAT': '1', 'VT7_SAT_FORCE': opt, 'VT7_SAT_RESERVE': '0', 'VT7_SAT_MIN_NET': '-99999'}) if opt else load('B0', {})
    g = kagsim.Game(seed); shops = None
    for t in range(719):
        oa = g.observe(1 - seat); ob = g.observe(seat)
        if t == 144: shops = list((ob.get('town') or {}).get('unlocked_shops') or [])[:2]
        a = A.agent(oa); b = B.agent(ob)
        g.step(b, a) if seat == 0 else g.step(a, b)
    f = g.observe(0)['farms']
    st = B._state; ev = (st.get('sat_evals') or {}); sat = st.get('sat')
    proj = None
    if sat and isinstance(sat, dict):
        for c in ev.get(sat['start'], []):
            if c[1] == sat['crop']: proj = c[0]
    return seed, opt, seat, '|'.join(shops or []), float(f[seat]['money']), float(f[1 - seat]['money']), proj, (sat['crop'] if sat and isinstance(sat, dict) else None)


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEEDS', '40')); seeds = [2000003 + 104729 * i for i in range(N)]
    jobs = [(s, opt, seat) for s in seeds for opt in [''] + OPTIONS for seat in (0, 1)]
    t0 = time.time(); P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=60)
    res = P.map(game, jobs, chunksize=4); P.close(); P.join(); print('%d 局 [%.0fs]' % (len(res), time.time() - t0))
    basem = {(s, seat): m for s, opt, seat, sh, m, om, pj, cr in res if opt == ''}
    rows = [(s, opt, seat, sh, m - basem[(s, seat)], pj, cr) for s, opt, seat, sh, m, om, pj, cr in res if opt]
    json.dump(rows, open('/mnt/d/kaggle/data/reports/sat_calib.json', 'w'))
    print('%-14s %6s %8s %8s %8s %8s | 投影>0 的局: 均实际 | 投影<=0 的局: 均实际' % ('选项', '局数', '触发', '均增益', '正增益率', '投影均'))
    for opt in OPTIONS:
        r = [x for x in rows if x[1] == opt]; on = [x for x in r if x[6]]
        if not on: print('%-14s %6d 未触发' % (opt, len(r))); continue
        gains = [x[4] for x in on]; pj = [x[5] for x in on if x[5] is not None]
        pos = [x[4] for x in on if x[5] is not None and x[5] > 0]; neg = [x[4] for x in on if x[5] is not None and x[5] <= 0]
        print('%-14s %6d %8d %+8.0f %7.0f%% %+8.0f | %3d 局 %+7.0f | %3d 局 %+7.0f' % (opt, len(r), len(on), sum(gains) / len(gains), 100.0 * sum(1 for g in gains if g > 0) / len(gains), (sum(pj) / len(pj)) if pj else 0, len(pos), (sum(pos) / len(pos)) if pos else 0, len(neg), (sum(neg) / len(neg)) if neg else 0))
    # 按店序看最佳选项
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for s, opt, seat, sh, g, pj, cr in rows:
        if cr: by[sh][opt].append(g)
    print('按前两店组合(均增益, 局数):')
    for sh, d in sorted(by.items()):
        print('  %-32s ' % sh + '  '.join('%s %+6.0f(%d)' % (o, sum(v) / len(v), len(v)) for o, v in sorted(d.items())))
