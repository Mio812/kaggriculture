# -*- coding: utf-8 -*-
# 单局解剖(0914):从回放取双方动作(steps[t+1].action), kagsim 原 seed 复现, 双方 telemetry 精确产量/销量/支出 + 动作统计 + 逐日钱/雇工/畜/地 + 家族识别(1-143 步前缀 vs 精英池簇)。
#   用法: python intent/replay_autopsy2.py <replay.json> [my_seat]
import os, sys, json, glob, hashlib, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from family_fingerprint import fingerprint, farm
rp = sys.argv[1]; j = json.load(open(rp)); st = j['steps']; seed = int((j.get('info') or {}).get('seed'))
names = (j.get('info') or {}).get('TeamNames') or ['?', '?']
my = int(sys.argv[2]) if len(sys.argv) > 2 else (1 if 'Mio' in str(names[1]) else 0)
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
tapes = []
for s in (0, 1):
    T = []
    for t in range(719):
        a = (st[t + 1][s].get('action') if t + 1 < len(st) else None) or PASS
        T.append({'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': [list(m) for m in (a.get('market') or [])]})
    tapes.append(T)
g = kagsim.Game(seed)
money = {0: {}, 1: {}}; hands_n = {0: collections.Counter(), 1: collections.Counter()}
for t in range(719):
    g.step(tapes[0][t], tapes[1][t])
    if t % 24 == 23:
        for s in (0, 1): money[s][t // 24] = g.observe(s)['farms'][s]['money']
f = [g.observe(s)['farms'][s] for s in (0, 1)]
print('复现终局: 席0 %.0f 席1 %.0f (回放 %s) seed %d 我方席 %d' % (f[0]['money'], f[1]['money'], [st[-1][s].get('reward') for s in (0, 1)], seed, my))
print('店序:', (g.observe(0)['town'] or {}).get('unlocked_shops'))
R = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani.json')); R0 = R['routes']['0']
pre0 = hashlib.md5('|'.join(farm(R0[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
for s in (0, 1):
    T = tapes[s]; h = hashlib.md5('|'.join(farm(T[t]) for t in range(1, 144)).encode()).hexdigest()[:8]
    same0 = sum(1 for t in range(1, 144) if farm(T[t]) == farm(R0[t]))
    fp = fingerprint(T, seed)              # 对 PASS 回放的产量结构(价格无关的部分)
    tel = g.telemetry(s)
    print('== 席 %d %s | 前缀簇 %s(与路线0 前缀同 %d/143)%s' % (s, names[s], h, same0, ' =血统' if h == pre0 else ''))
    print('   真局 telemetry: 产量 %s' % {k: v for k, v in tel['produced_by_item'].items() if v})
    print('   真局 销量 %s 收入 %.0f 支出 %.0f 丢弃 %d' % ({k: v for k, v in tel['sold_by_item'].items() if v}, tel['sell_revenue'], tel['total_spend'], tel.get('shed_discarded_units', 0)))
    print('   动作: 买地日 %s 雇/日 %.1f 峰 %d 畜(终) %s 种植 %s 收 %d 施 %d 浇 %d 喂 %d 照 %d 走 %d PASS %d 买麦 %d 买肥 %d' % (fp['land'], fp['hires_day'], fp['peak_crew'], fp['animals_end'], fp['plants'], fp['harv'], fp['fert'], fp['water'], fp['feed'], fp['care'], fp['moves'], fp['passes'], fp['buy_wheat'], fp['buy_fert']))
print('逐日钱(席0 / 席1):', ' '.join('d%d:%.0f/%.0f' % (d, money[0][d], money[1][d]) for d in (2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28)))
# 头 6 天两席市场单对照(现金分岔在哪)
for t in range(0, 144):
    m0 = tapes[0][t]['market']; m1 = tapes[1][t]['market']
    if m0 != m1 and (m0 or m1):
        print('  step %3d d%d h%2d | 席0 %s | 席1 %s' % (t, t // 24, t % 24, m0, m1))
