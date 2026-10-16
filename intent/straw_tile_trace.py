# -*- coding: utf-8 -*-
# 草莓逐株追踪(单机):每株 种植日 · 各日 (浇/肥/收件) · 消失日与原因(连续两天没浇 = 旱死;第 4 次产出后 = 自然衰亡;其它)。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2st')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
CROP = os.environ.get('CROP', 'STRAWBERRY')
plants = {}      # (tile, planted_day) -> dict(days={d: [w, f, h_units]}, gone=None, reason)
prev = {}
for i in range(719):
    o = g.observe(0); f = o['farms'][0]; T = f['tiles']; d, h = i // 24, i % 24
    A = a.agent(o)
    # 记录本小时动作
    units = [(A['farmer'], tuple(f['farmer']))] + list(zip(A['hands'], [tuple(x) for x in f.get('hands') or []]))
    for op, pos in units:
        if not op: continue
        t = T[pos[1]][pos[0]]
        if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == CROP:
            key = (pos, int(t.get('planted_day', d)))
            rec = plants.setdefault(key, dict(days=collections.defaultdict(lambda: [0, 0, 0]), gone=None, reason=''))
            if op[0] == 'WATER': rec['days'][d][0] += 1
            elif op[0] == 'FERTILIZE': rec['days'][d][1] += 1
            elif op[0] == 'HARVEST':
                age = d - key[1]
                if age >= 10: rec['days'][d][2] += int(t.get('yield_units', 0))
    if h == 0:
        # 消失检测:上一天 h23 还在的株, 今天 h0 不在了
        for key, rec in plants.items():
            if rec['gone'] is None:
                (x, y), pd = key
                t = T[y][x]
                if not (isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == CROP and int(t.get('planted_day', -1)) == pd):
                    rec['gone'] = d
                    age = d - pd
                    last = prev.get(key)
                    if age >= 17: rec['reason'] = '第4产后衰亡'
                    elif last is not None and int(last.get('consecutive_unwatered', 0)) >= 1 and not last.get('watered_today'): rec['reason'] = '旱死(两天没浇)'
                    else: rec['reason'] = '其它(龄%d 昨unw=%s 昨浇=%s)' % (age, last.get('consecutive_unwatered') if last else '?', last.get('watered_today') if last else '?')
    if h == 23:
        for key in plants:
            (x, y), pd = key; t = T[y][x]
            if isinstance(t, dict) and t.get('kind') == 'PLANT': prev[key] = dict(t)
    g.step(A, PASS)
print('%s 株数 %d' % (CROP, len(plants)))
for key, rec in sorted(plants.items(), key=lambda kv: kv[0][1]):
    (x, y), pd = key
    hs = [(dd, v[2]) for dd, v in sorted(rec['days'].items()) if v[2] > 0]
    ws = [dd for dd, v in sorted(rec['days'].items()) if v[0]]
    fs = [dd for dd, v in sorted(rec['days'].items()) if v[1]]
    print('(%d,%d) 种d%-2d 收%-28s 浇%-3d 肥d%-16s 消失d%s %s' % (x, y, pd, ' '.join('d%d:%d' % h_ for h_ in hs), len(ws), ','.join(map(str, fs)), rec['gone'], rec['reason']))
