# -*- coding: utf-8 -*-
# M2b ①:喂食中间态的【劳动台账】—— 参照系是引擎,不是任何对手(单机 vs PASS = 零输入基线)。
#
# 引擎账(sim.hpp daily_refresh_animals):
#   unfed = fed ? 0 : unfed+1;  unfed>=2 逃跑                       ⇒ 隔一天不喂安全, 连续两天必死
#   产出夜: yield += 1 + (fed ? pending : 0); pending = 0             ⇒ 前夜没喂, 累积奖励作废
#   if (cared && fed) pending += 1                                     ⇒ 奖励只在"喂+照料同日"累积
# 推导稳态:牛(间隔2) 天天喂照 = 3/周期, 只前夜喂 = 2/周期;羊(间隔3) = 4 vs 3。
#
# 量三样(多种子):
#   ① 畜牧到访步数(FEED/CARE/COLLECT/HARVEST 在畜格上的动作 + 为它们走的路)与总生产性动作
#   ② 奶/毛产量(每次 FEED 换多少件)—— 与推导稳态对照 = 验模型
#   ③ 省下的步数去了哪(生产性 / 走路 / 空转 的变化)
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
ANIMAL_OPS = {'FEED', 'CARE', 'COLLECT_FERTILIZER'}


def _w(args):
    genome_path, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    os.environ['VR2_GENOME'] = genome_path
    import kagsim, grand_arena as GA
    a = GA.load_agent(VR2, 'vr2_' + os.path.basename(genome_path).replace('.json', ''))
    g = kagsim.Game(int(seed))
    c = collections.Counter()
    produced = collections.Counter()
    units = 0
    escapes = 0
    prev_animals = None
    for i in range(719):
        o = g.observe(0)
        f = o['farms'][0]
        # 逃跑计数:畜格数比昨天少而仓里没新畜
        if i % 24 == 0:
            n_anim = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
            if prev_animals is not None and n_anim < prev_animals:
                escapes += prev_animals - n_anim
            prev_animals = n_anim
        try:
            A = a.agent(o)
        except Exception:
            A = dict(PASS)
        ops = [A.get('farmer') or ['PASS']] + list(A.get('hands') or [])[:len(f.get('hands') or [])]
        units += len(ops)
        for op in ops:
            k = op[0] if op else 'PASS'
            if k in PROD: c['prod'] += 1
            elif k in MOVE: c['move'] += 1
            elif k in ('PICKUP', 'DROP'): c['shed'] += 1
            else: c['pass'] += 1
            if k in ANIMAL_OPS: c[k] += 1
        for m in A.get('market') or []:
            if m and m[0] == 'SELL' and len(m) > 2:
                try: produced[m[1]] += int(m[2])
                except Exception: pass
        g.step(A, PASS)
    o = g.observe(0)
    shed = (o.get('private') or {}).get('shed') or {}
    for k in ('MILK', 'WOOL', 'EGG'):
        produced[k] += int(shed.get(k, 0))
    return dict(seed=seed, money=float(o['farms'][0]['money']), units=units, escapes=escapes,
                **{k: c[k] for k in ('prod', 'move', 'shed', 'pass', 'FEED', 'CARE', 'COLLECT_FERTILIZER')},
                MILK=produced['MILK'], WOOL=produced['WOOL'], EGG=produced['EGG'],
                n_anim_end=prev_animals or 0)


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '8'))
    SEEDS = [1000003 + 7919 * (i + 2100) for i in range(N)]
    base = json.load(open(OUT + '/g_pivot3.json')) if os.path.exists(OUT + '/g_pivot3.json') else {}
    pol = {'daily(全喂)': 3, 'sparse(必喂∪前夜)': 7}
    paths = {}
    for nm, pm in pol.items():
        p = OUT + '/g_feed_%d.json' % pm
        json.dump({'pivot_mode': pm}, open(p, 'w'))
        paths[nm] = p
    P = Pool(12, maxtasksperchild=2)
    t0 = time.time()
    res = {nm: P.map(_w, [(paths[nm], s) for s in SEEDS]) for nm in pol}
    P.close(); P.join()
    print('M2b ① 喂食中间态台账:单机(对 PASS = 引擎零输入基线),%d 种子,参照系 = 引擎  [%.0fs]' % (N, time.time() - t0))
    print()
    keys = [('money', '终局钱'), ('prod', '生产性动作'), ('move', '走路'), ('pass', '空转'),
            ('FEED', 'FEED'), ('CARE', 'CARE'), ('MILK', '奶'), ('WOOL', '毛'), ('escapes', '逃跑'), ('n_anim_end', '终局畜')]
    hdr = '%-20s' % '策略'
    for _, lab in keys: hdr += ' %10s' % lab
    print(hdr); print('-' * len(hdr))
    stats = {}
    for nm in pol:
        r = res[nm]
        line = '%-20s' % nm
        stats[nm] = {}
        for k, _ in keys:
            v = np.array([x[k] for x in r], float)
            stats[nm][k] = (v.mean(), v.std(ddof=1) / np.sqrt(len(v)))
            line += ' %10.0f' % v.mean()
        print(line)
    a, b = list(pol)[0], list(pol)[1]
    print()
    print('%-20s' % ('Δ ' + b + ' − ' + a), end='')
    for k, _ in keys:
        d = stats[b][k][0] - stats[a][k][0]
        se = (stats[a][k][1] ** 2 + stats[b][k][1] ** 2) ** 0.5
        print(' %10s' % ('%+.0f(%.1fσ)' % (d, abs(d) / se if se > 0 else 0)), end='')
    print()
    print()
    # 引擎模型验证:每次 FEED 换多少奶/毛
    for nm in pol:
        r = res[nm]
        feed = sum(x['FEED'] for x in r); milk = sum(x['MILK'] for x in r); wool = sum(x['WOOL'] for x in r)
        print('  %-20s 每次 FEED 换 %.2f 件(奶+毛);总生产性 %d 中畜牧占 %.0f%%'
              % (nm, (milk + wool) / max(1, feed), sum(x['prod'] for x in r),
                 100.0 * sum(x['FEED'] + x['CARE'] + x['COLLECT_FERTILIZER'] for x in r) / max(1, sum(x['prod'] for x in r))))
    print()
    print('读法:① 省下的 FEED+CARE 步数 = 中间态删掉的强制任务;② 它们变成了 生产性/走路/空转 里的哪一项;')
    print('      ③ 奶/毛 每周期 3→2(牛)/ 4→3(羊)是引擎推导的代价, 实测偏离即模型有错。参照系是引擎上界 12 生产性/单位·日。')
    json.dump({nm: res[nm] for nm in pol}, open(OUT + '/feed_policy_ledger.json', 'w'))
