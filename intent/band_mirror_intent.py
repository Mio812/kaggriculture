# -*- coding: utf-8 -*-
# 0926 意图层对照(USER「只从数据上学习, 意图没学习到」):2400+ 对 2200-2400 的真实天梯局里, d6 双方农场逐格相同(同骨架镜像)的那些局,
#   高分一方「什么时候、往哪个方向」偏离原生计划、钱差在哪几天拉开、收官改了多少;与 h26 在 2200+ 的天梯局(我方 vs 对手)同口径对照。
#   逐局用 kagsim_tel2 按原种子/原店序重放双方真实动作(steps[t+1].action)。
#   「仍在原生路线」= 该席位农场键 == tetsutani 原生路由按前两店所选路线在路由表里记录的同步键(216/288)。
#   用法: python intent/band_mirror_intent.py [最多局数=250]
import sys, os, json, glob, csv, collections, statistics as st, importlib.util
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
import pyarrow.parquet as pq
MAXN = int(sys.argv[1]) if len(sys.argv) > 1 else 250
GM = '/mnt/d/kaggle/data/gm_episodes/0926'; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; MY = {'Z-A', 'MioValentine'}
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
spec = importlib.util.spec_from_file_location('m', '/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h28_tet.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m._hybrid_load(); ns = m._HY['ns']; KEYS = m._R.get('state_keys') or {}; IDMAP = m._R.get('v43_idmap') or {}
def native_oid(shops):
    s2 = tuple(shops[:2]); use_new = s2.count('YARN_STORE') <= 0
    vid = ns['_R108_SHOP_ROUTES'].get(s2, 100) if use_new else ns['_R110_OLD_SHOPS'].get(s2, 0)
    vid = ns['_V92_TABLE'].get(s2, vid)
    return vid if vid < 13 else int(IDMAP.get(str(vid), -1))
def cells(f): return [[m._j1_cell(x) for x in row] for row in f['tiles']]
def herd(f): return collections.Counter(c.get('animal') for row in f['tiles'] for c in row if isinstance(c, dict) and c.get('animal'))
def crops(f): return collections.Counter(c.get('crop') for row in f['tiles'] for c in row if isinstance(c, dict) and c.get('kind') == 'PLANT')
def analyze(J, hs):
    """hs = 高分(或我方)席位;返回逐日轨迹 + 偏离信息"""
    ST = J['steps']; info = J.get('info') or {}
    seed = info.get('seed') or (J.get('configuration') or {}).get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    oid = native_oid(shops); lo = 1 - hs
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed))
    out = {'shops': shops[:3], 'margin': {}, 'nd': {}, 'native': {}, 'herd': {}, 'crops': {}, 'rev': {}}
    for t in range(720):
        if t % 24 == 0 and t // 24 in (6, 9, 12, 15, 18, 21, 24, 27):
            d = t // 24; o = g.observe(hs); f = o['farms']
            out['margin'][d] = f[hs]['money'] - f[lo]['money']
            a, b = cells(f[hs]), cells(f[lo]); out['nd'][d] = sum(1 for y in range(10) for x in range(10) if a[y][x] != b[y][x])
            if d in (9, 12):
                for nm, s in (('hi', hs), ('lo', lo)):
                    oo = dict(o); oo['player'] = s
                    out['native']['%s%d' % (nm, d)] = (KEYS.get(str(oid)) or {}).get(str(t)) == m._j1_key(oo)
            if d in (12, 18, 24):
                out['herd'][d] = (dict(herd(f[hs])), dict(herd(f[lo]))); out['crops'][d] = (dict(crops(f[hs])), dict(crops(f[lo])))
            tl = (g.telemetry(hs), g.telemetry(lo)); out['rev'][d] = ({it: tl[0]['sell_rev_by_item'][it] for it in P}, {it: tl[1]['sell_rev_by_item'][it] for it in P})
        if t < 719: g.step(acts[0][t], acts[1][t])
    fin = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    tl = (g.telemetry(hs), g.telemetry(lo))
    out['final'] = fin[hs]['money'] - fin[lo]['money']; out['won'] = out['final'] > 0
    out['rev'][29] = ({it: tl[0]['sell_rev_by_item'][it] for it in P}, {it: tl[1]['sell_rev_by_item'][it] for it in P})
    out['prod'] = ({it: tl[0]['produced_by_item'][it] for it in P}, {it: tl[1]['produced_by_item'][it] for it in P})
    return out
def band(x): return 'hi' if x >= 2400 else ('mid' if x >= 2200 else None)
want = {}
for r in csv.DictReader(open(GM + '/episodes.csv', encoding='utf-8')):
    if r['type'] != 'EPISODE_TYPE_PUBLIC': continue
    try: b0, b1 = band(float(r['rating_0'])), band(float(r['rating_1']))
    except Exception: continue
    if {b0, b1} == {'hi', 'mid'}: want[int(r['episode_id'])] = 0 if b0 == 'hi' else 1
pf = pq.ParquetFile(GM + '/replays_2026-09f.parquet'); R = {'band': [], 'us': []}; n = 0
for gi in range(pf.metadata.num_row_groups):
    if n >= MAXN: break
    ids = pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist()
    if not any(i in want for i in ids): continue
    tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
    for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
        if eid not in want or n >= MAXN: continue
        try:
            J = json.loads(js); o = analyze(J, want[eid]); o['ep'] = eid; R['band'].append(o); n += 1
        except Exception as e:
            print('skip', eid, repr(e)[:80])
for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_56554227/1*.json')):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: continue
    o = analyze(J, mine[0]); o['ep'] = os.path.basename(fp)[:9]; R['us'].append(o)
json.dump(R, open('/mnt/d/kaggle/data/analysis/_band_mirror_intent.json', 'w'), default=str)
def summary(L, lab):
    mir = [o for o in L if o['nd'].get(6) == 0]
    print('\n== %s: %d 局, d6 镜像 %d 局(其中高分/我方胜 %d)' % (lab, len(L), len(mir), sum(o['won'] for o in mir)))
    if not mir: return
    for sub, S in (('胜', [o for o in mir if o['won']]), ('负', [o for o in mir if not o['won']])):
        if not S: continue
        print(' [%s %d 局] 钱差中位 逐日: %s | 终 %+.0f' % (sub, len(S), ' '.join('d%d %+.0f' % (d, st.median(o['margin'][d] for o in S)) for d in (6, 9, 12, 15, 18, 21, 24, 27)), st.median(o['final'] for o in S)))
        print('   分叉格数中位: %s' % ' '.join('d%d %d' % (d, st.median(o['nd'][d] for o in S)) for d in (9, 12, 15, 18, 21, 24)))
        nat = lambda nm, d: sum(1 for o in S if o['native'].get('%s%d' % (nm, d)))
        print('   仍在原生路线(键一致): 高/我 d9 %d d12 %d · 低/对手 d9 %d d12 %d' % (nat('hi', 9), nat('hi', 12), nat('lo', 9), nat('lo', 12)))
        seg = lambda o, a, b, it: (o['rev'][b][0][it] - o['rev'][a][0][it]) - (o['rev'][b][1][it] - o['rev'][a][1][it])
        for a, b in ((6, 15), (15, 24), (24, 29)):
            print('   收入差 d%d-%d: ' % (a, b) + ' '.join('%s %+.0f' % (it[:4], st.mean(seg(o, a, b, it) for o in S)) for it in P))
        print('   产量差(整局): ' + ' '.join('%s %+.1f' % (it[:4], st.mean(o['prod'][0][it] - o['prod'][1][it] for o in S)) for it in P if it != 'FERTILIZER'))
        hd = lambda o, d, a: o['herd'][d][0].get(a, 0) - o['herd'][d][1].get(a, 0)
        print('   畜群差 d18: 牛 %+.1f 羊 %+.1f 鸡 %+.1f | 作物格差 d18: ' % tuple(st.mean(hd(o, 18, a) for o in S) for a in ('COW', 'SHEEP', 'CHICKEN')) +
              ' '.join('%s %+.1f' % (c[:4], st.mean(o['crops'][18][0].get(c, 0) - o['crops'][18][1].get(c, 0) for o in S)) for c in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')))
summary(R['band'], '2400+ 对 2200-2400(高分一方视角)')
summary(R['us'], 'h26 天梯 2200+(我方视角)')
