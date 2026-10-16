# -*- coding: utf-8 -*-
# 规模前提测试:基因组拉到满配, 执行器能否把农场撑到让【劳动】成为约束?
#   读数:终局前的在产格数/畜数曲线 · 空转 · 丢任务总数 · 生产性/单位·日 · 钱
#   若空转不归零、丢任务为 0 而规模上不去 => 瓶颈在早期经济(现金/买地/买畜的门), 不在劳动。
#   参照系 = 引擎:上界 12 生产性/单位·日;LP 双人上界 $123-163k。单机对 PASS。
import os, sys, json, collections, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
VR2 = '/mnt/d/kaggle/kaggriculture/dev_vR2.py'
OUT = '/mnt/d/kaggle/data/index/cem_vr2'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
PROD = {'PLANT', 'WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'DIG',
        'BUILD_COOP', 'BUILD_PASTURE', 'PLACE'}
MOVE = {'NORTH', 'SOUTH', 'EAST', 'WEST'}


def _w(args):
    genome_path, seed = args
    exe = VR2
    if '@' in genome_path:                                # 执行器 A/B:genome.json@executor.py(同种子配对)
        genome_path, exe = genome_path.split('@', 1)
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    os.environ['VR2_GENOME'] = genome_path
    import kagsim, grand_arena as GA
    a = GA.load_agent(exe, 'vr2s_' + os.path.basename(genome_path).replace('.json', '') + '_'
                      + os.path.basename(exe).replace('.py', ''))
    g = kagsim.Game(int(seed))
    c = collections.Counter(); units = 0
    curve = []
    for i in range(719):
        o = g.observe(0); f = o['farms'][0]
        if i % 24 == 12:
            crops = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT')
            anim = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
            curve.append((i // 24, crops, anim, len(f.get('hands') or []), f['money']))
        try: A = a.agent(o)
        except Exception: A = dict(PASS)
        ops = [A.get('farmer') or ['PASS']] + list(A.get('hands') or [])[:len(f.get('hands') or [])]
        units += len(ops)
        for op in ops:
            k = op[0] if op else 'PASS'
            c['prod' if k in PROD else 'move' if k in MOVE else 'shed' if k in ('PICKUP', 'DROP') else 'pass'] += 1
        g.step(A, PASS)
    o = g.observe(0)
    esc = sum(max(0, curve[j - 1][2] - curve[j][2]) for j in range(1, len(curve)))   # 畜数日间下降 = 逃跑(下界)
    return dict(seed=seed, money=float(o['farms'][0]['money']), units=units, curve=curve, esc=esc,
                dropped=int(getattr(a, 'S', {}).get('dropped_total', 0)),
                **{k: c[k] for k in ('prod', 'move', 'shed', 'pass')})


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '6'))
    SEEDS = [1000003 + 7919 * (i + 2100) for i in range(N)]
    G = {
        '默认(48格/9畜)': {},
        '满配(45麦25瓜40莓/12牛12羊/14人)': dict(wheat_tiles=45, melon_tiles=25, straw_tiles=40, cows=12, sheep=12,
                                          hands_p1=6, hands_p2=12, hands_p3=14, hands_p4=10,
                                          q_ne_day=2, q_sw_day=6, animal_ring=2, cash_reserve=0, pivot_mode=3),
        '满配+16人': dict(wheat_tiles=45, melon_tiles=25, straw_tiles=40, cows=12, sheep=12,
                       hands_p1=6, hands_p2=14, hands_p3=16, hands_p4=10,
                       q_ne_day=2, q_sw_day=6, animal_ring=2, cash_reserve=0, pivot_mode=3),
    }
    paths = {}
    for i, (nm, gd) in enumerate(G.items()):
        p = OUT + '/g_scale_%d.json' % i
        json.dump(gd, open(p, 'w')); paths[nm] = p
    P = Pool(12, maxtasksperchild=2)
    t0 = time.time()
    res = {nm: P.map(_w, [(paths[nm], s) for s in SEEDS]) for nm in G}
    P.close(); P.join()
    print('规模前提测试:单机对 PASS,%d 种子;参照系 = 引擎上界 12 生产性/单位·日  [%.0fs]' % (N, time.time() - t0))
    print()
    print('%-30s %8s %8s %8s %8s %8s %10s %8s' % ('基因组', '钱', '生产性', '走路', '空转', '丢任务', '生产/单位日', '单位·步'))
    print('-' * 96)
    for nm in G:
        r = res[nm]
        m = lambda k: np.mean([x[k] for x in r])
        print('%-30s %8.0f %8.0f %8.0f %8.0f %8.0f %10.1f %8.0f'
              % (nm, m('money'), m('prod'), m('move'), m('pass'), m('dropped'), 24.0 * m('prod') / max(1, m('units')), m('units')))
    print()
    print('在产格数 / 畜数 / 雇工(种子均值):')
    print('  %-30s ' % '日' + ' '.join('%9d' % d for d in (2, 5, 8, 11, 14, 17, 20, 23, 26)))
    for nm in G:
        r = res[nm]
        row = []
        for d in (2, 5, 8, 11, 14, 17, 20, 23, 26):
            cs = np.mean([x['curve'][d][1] for x in r]); an = np.mean([x['curve'][d][2] for x in r]); hh = np.mean([x['curve'][d][3] for x in r])
            row.append('%3.0f/%2.0f/%2.0f' % (cs, an, hh))
        print('  %-30s ' % nm[:30] + ' '.join('%9s' % s for s in row))
    print()
    print('读法:满配下 若 空转→0 且 丢任务>0 => 劳动开始约束, ①②③ 有意义;若空转仍大而规模上不去 => 瓶颈在早期经济门。')
    json.dump({nm: res[nm] for nm in G}, open(OUT + '/scale_probe.json', 'w'))
