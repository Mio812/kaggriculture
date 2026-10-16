# -*- coding: utf-8 -*-
# 放畜链路探针:逐小时打印 农夫的 PICKUP/PLACE、各单位的 BUILD_*、盘面栏数、仓里畜数、已放畜数。
# 问题(现金流探针 0909):d0 买 5 头畜, d1-d4 盘面一直只有 3 头 —— 另 2 头在仓里躺了 5 天($1,000 死资本 + 每天少 2 份肥)。
import os, sys
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2p')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAYS = int(os.environ.get('DAYS', '6'))
ANIM = ('COW', 'SHEEP', 'GOOSE')
for i in range(24 * DAYS):
    o = g.observe(0); f = o['farms'][0]; sh = (o.get('private') or {}).get('shed') or {}
    A = a.agent(o)
    d, h = i // 24, i % 24
    ev = []
    fa = A['farmer']
    if fa and fa[0] in ('PICKUP', 'PLACE', 'BUILD_PASTURE', 'BUILD_COOP') and (fa[0] != 'PICKUP' or fa[1] in ANIM):
        ev.append('农夫 %s@%s' % ('/'.join(map(str, fa)), tuple(f['farmer'])))
    for x, p in zip(A['hands'], f.get('hands') or []):
        if x and x[0].startswith('BUILD_'):
            ev.append('雇 %s@%s' % (x[0][6:], tuple(p)))
    mk = [m for m in A['market'] if m and m[0] == 'BUY_ANIMAL']
    if mk: ev.append('买 ' + ' '.join('/'.join(map(str, m)) for m in mk))
    if ev or h == 0:
        past = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'PASTURE')
        coop = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'COOP')
        placed = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
        print('d%d h%02d $%-5.0f 栏 P%d C%d 已放%d 仓畜 %s | %s' % (
            d, h, f['money'], past, coop, placed, ' '.join('%s%d' % (k[:1], sh.get(k, 0)) for k in ANIM if sh.get(k)), '; '.join(ev)), flush=True)
    g.step(A, PASS)
