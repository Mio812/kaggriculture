# -*- coding: utf-8 -*-
# 对手画像:把池里每条录带在单机(对 PASS)里放到各边界(144/216/288/360), 读它农场的可观测特征
#   (在产格按作物 / 畜数按种 / 已解锁象限 / 现金)。对手农场在观测里是公开的(obs['farms'][1-p]), 活体局里同样能读。
# 用途:vT5 按【本局对手在边界处的画像】找池里最像的对手, 用矩阵里成员对这些对手的战绩来选后续(上下文老虎机的表格版)。
import os, sys, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
sys.path.insert(0, SIM)
import kagsim
AN = '/mnt/d/kaggle/data/analysis'
IDX = '/mnt/d/kaggle/data/index'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
BOUNDS = (144, 216, 288, 360)


def profile(farm):
    c = {'WHEAT': 0, 'CARROT': 0, 'TOMATO': 0, 'STRAWBERRY': 0, 'MELON': 0, 'COW': 0, 'SHEEP': 0, 'GOOSE': 0, 'PLANT': 0, 'STRUCT': 0}
    for row in farm['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('kind') == 'PLANT':
                    c['PLANT'] += 1; c[t.get('crop', 'WHEAT')] = c.get(t.get('crop', 'WHEAT'), 0) + 1
                if t.get('animal'):
                    c[t['animal']] += 1
                if t.get('kind') in ('PASTURE', 'COOP'):
                    c['STRUCT'] += 1
    c['QUAD'] = len(farm.get('unlocked_quadrants') or [])
    c['MONEY'] = float(farm['money'])
    c['HANDS'] = len(farm.get('hands') or [])
    return c


def _one(f):
    j = json.load(open(f)); tape = j['tape']; seat = int(j.get('seat', 0))
    g = kagsim.Game(1000003)
    out = {}
    for i in range(max(BOUNDS)):
        if i in BOUNDS:
            out[str(i)] = profile(g.observe(0)['farms'][seat])
        a = tape[i] if i < len(tape) else PASS
        if seat == 0: g.step(a, PASS)
        else: g.step(PASS, a)
    return os.path.basename(f), out


if __name__ == '__main__':
    from multiprocessing import Pool
    files = []
    for d in ('ladder_opp_tapes_top100', 'ladder_opp_tapes_elite'):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = json.load(open(f))
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                files.append(f)
    P = Pool(12); res = dict(P.map(_one, files)); P.close(); P.join()
    json.dump(res, open(IDX + '/pool_profiles.json', 'w'))
    print('池画像 %d 条 → pool_profiles.json' % len(res))
    for k in list(res)[:3]:
        print(k, {b: {x: v for x, v in res[k][b].items() if v} for b in ('144',)})
