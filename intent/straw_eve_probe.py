# -*- coding: utf-8 -*-
# 草莓产出前夜探针(单机):每个莓格每个前夜(龄 9/11/13/15)当天 是否施肥(肥效覆盖)/是否浇水/次日晨 yield_units, 以及为什么没施(仓肥/任务丢)。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2se')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
EVES = (9, 11, 13, 15)
stat = collections.Counter(); rows = []
for i in range(719):
    o = g.observe(0); f = o['farms'][0]; T = f['tiles']; d, h = i // 24, i % 24
    if h == 23:
        sh = (o.get('private') or {}).get('shed') or {}
        for y, row in enumerate(T):
            for x, t in enumerate(row):
                if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY':
                    age = d - int(t.get('planted_day', d))
                    if age in EVES:
                        fert = int(t.get('fertilized_until_day', -1)) >= d; wat = bool(t.get('watered_today'))
                        stat['eve'] += 1; stat['fert'] += fert; stat['water'] += wat; stat['both'] += (fert and wat)
                        rows.append((d, (x, y), age, fert, wat, int(sh.get('FERTILIZER', 0))))
    A = a.agent(o); g.step(A, PASS)
print('莓前夜 %d 次:施肥覆盖 %d (%.0f%%) 浇水 %d (%.0f%%) 两者 %d (%.0f%%)' % (stat['eve'], stat['fert'], 100.0 * stat['fert'] / max(1, stat['eve']),
      stat['water'], 100.0 * stat['water'] / max(1, stat['eve']), stat['both'], 100.0 * stat['both'] / max(1, stat['eve'])))
miss = [r for r in rows if not (r[3] and r[4])]
print('未达标的前夜(日, 格, 龄, 肥, 水, 当时仓肥):'); print(' '.join('d%d%s龄%d%s%s仓%d' % (r[0], r[1], r[2], 'F' if r[3] else '-', 'W' if r[4] else '-', r[5]) for r in miss[:40]))
