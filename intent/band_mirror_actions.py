# -*- coding: utf-8 -*-
# 0926 意图层对照 · 动作差异:2400+ 对 2200-2400 的 d6 镜像局(农场到 d21 逐格相同)里, 高分方与低分方同状态下的动作差:
#   单位动作(浇水/施肥/收获/照料/喂/种/收肥)按作物与时段计数、卖单件数按品类与时段、买入(产品/种子/畜)、雇工;配对差(高 − 低), 胜局与负局分开。
#   同口径对照 h26 天梯 2200+ 局(我方 − 对手)。只读回放(steps[t][s].observation + steps[t+1][s].action), 不重放引擎。
#   用法: python intent/band_mirror_actions.py
import sys, os, json, glob, collections, statistics as st
import pyarrow.parquet as pq
GM = '/mnt/d/kaggle/data/gm_episodes/0926'; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
R0 = json.load(open('/mnt/d/kaggle/data/analysis/_band_mirror_intent.json'))
want = {int(o['ep']): o for o in R0['band'] if str(o['nd'].get('6', o['nd'].get(6))) == '0'}
SEG = lambda d: 'a' if d < 15 else ('b' if d < 24 else 'c')           # a = d6-14, b = d15-23, c = d24-29
def tile_at(farm, pos):
    try: return farm['tiles'][int(pos[1])][int(pos[0])]
    except Exception: return None
def count(ST, s):
    C = collections.Counter()
    for t in range(144, 719):
        o = ST[t][s]['observation'] if 'farms' in ST[t][s]['observation'] else ST[t][0]['observation']
        a = (ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS
        farm = o['farms'][s]; seg = SEG(t // 24)
        units = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        pos = [farm.get('farmer')] + list(farm.get('hands') or [])
        for u, cmd in enumerate(units):
            if not cmd or not isinstance(cmd, list): continue
            op = cmd[0]
            if op in ('WATER', 'FERTILIZE', 'HARVEST'):
                tl = tile_at(farm, pos[u]) if u < len(pos) and pos[u] else None
                crop = (tl or {}).get('crop') if isinstance(tl, dict) else None
                C['%s_%s_%s' % (op[:4], (crop or '?')[:4], seg)] += 1; C['%s_%s' % (op[:4], seg)] += 1
            elif op in ('CARE', 'FEED', 'COLLECT_FERTILIZER', 'PLANT', 'DIG'):
                C['%s_%s' % (op[:4], seg)] += 1
                if op == 'PLANT' and len(cmd) > 1: C['PLAN_%s_%s' % (str(cmd[1])[:4], seg)] += 1
        for mo in a.get('market') or []:
            if not mo or not isinstance(mo, list): continue
            if mo[0] == 'SELL' and len(mo) > 2: C['SELL_%s_%s' % (str(mo[1])[:4], seg)] += int(mo[2])
            elif mo[0] == 'BUY_PRODUCT' and len(mo) > 2: C['BUYP_%s_%s' % (str(mo[1])[:4], seg)] += int(mo[2])
            elif mo[0] == 'BUY_SEED' and len(mo) > 2: C['BUYS_%s' % seg] += int(mo[2])
            elif mo[0] == 'BUY_ANIMAL' and len(mo) > 2: C['BUYA_%s' % seg] += int(mo[2])
            elif mo[0] == 'HIRE': C['HIRE_%s' % seg] += 1
            elif mo[0] == 'BUY_LAND': C['LAND_%s' % seg] += 1
    return C
pairs = {'band_W': [], 'band_L': [], 'us_W': [], 'us_L': []}
pf = pq.ParquetFile(GM + '/replays_2026-09f.parquet')
for gi in range(pf.metadata.num_row_groups):
    ids = pf.read_row_group(gi, columns=['episode_id']).column(0).to_pylist()
    if not any(i in want for i in ids): continue
    tb = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
    for eid, js in zip(tb.column(0).to_pylist(), tb.column(1).to_pylist()):
        if eid not in want: continue
        J = json.loads(js); ST = J['steps']; o = want[eid]
        # 高分席位: episodes.csv 里 rating 高的一方;band_mirror_intent 存的 margin 是高分方视角 ⇒ 用 farms 终局钱反推高分席位
        fin = ST[-1][0]['observation']['farms']; hs = 0 if (fin[0]['money'] - fin[1]['money'] > 0) == bool(o['won']) else 1
        c_hi, c_lo = count(ST, hs), count(ST, 1 - hs)
        pairs['band_W' if o['won'] else 'band_L'].append((c_hi, c_lo))
for fp in sorted(glob.glob('/mnt/d/kaggle/data/ladder_56554227/1*.json')):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; mine = [s for s in (0, 1) if names[s] in MY]
    if len(mine) != 1: continue
    ST = J['steps']; me = mine[0]; fin = ST[-1][0]['observation']['farms']
    pairs['us_W' if fin[me]['money'] > fin[1 - me]['money'] else 'us_L'].append((count(ST, me), count(ST, 1 - me)))
keys = sorted(set(k for L in pairs.values() for a, b in L for k in list(a) + list(b)))
print('局数:', {k: len(v) for k, v in pairs.items()})
print('%-22s %9s %9s %9s %9s   (配对差均值: 高−低 / 我−对手)' % ('项', '强胜', '强负', '我胜', '我负'))
for k in keys:
    row = []
    for g in ('band_W', 'band_L', 'us_W', 'us_L'):
        L = pairs[g]; row.append(st.mean(a.get(k, 0) - b.get(k, 0) for a, b in L) if L else float('nan'))
    if max(abs(x) for x in row if x == x) >= 1.0:
        print('%-22s %9.1f %9.1f %9.1f %9.1f' % (k, *row))
