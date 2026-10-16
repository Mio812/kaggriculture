# -*- coding: utf-8 -*-
# 解剖 vN22c 对 atl132 的崩盘: −276(近平局) -> −24,388。
# USER 假设: 早收 + 忽略施肥 => 要么撞进市场陷阱, 要么烧光工时却没资本争后期地块。
# 做法: 同一 seed 同一录带, vN22a / vN22c 各跑一遍, 逐日对齐 15 项状态, 找出解耦的那一刻。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

TAPE = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105468805_35d567.json'
DEV = '/home/mio/kaggriculture/dev'
SEAT = int(os.environ.get('SEAT', '0'))
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']


def run(path):
    os.environ['TAPE_FILE'] = TAPE
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(TAPE))['seed']))
    rows = []
    acts = collections.Counter()
    day_acts = collections.defaultdict(collections.Counter)
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        me_obs = o0 if SEAT == 0 else o1
        act = a.agent(me_obs)
        day = step // 24
        for op in [act.get('farmer')] + list(act.get('hands') or []):
            if op:
                acts[op[0]] += 1
                day_acts[day][op[0]] += 1
        for mo in (act.get('market') or []):
            if mo:
                day_acts[day]['MKT_' + mo[0]] += 1
                if mo[0] == 'SELL' and len(mo) > 2:
                    day_acts[day]['sold_units'] += int(mo[2])
        if step % 24 == 23:                       # 每天最后一步收状态
            f = me_obs['farms'][SEAT]; fo = me_obs['farms'][1 - SEAT]
            tiles = f.get('tiles') or []
            flat = []
            for r in tiles:
                flat.extend(r if isinstance(r, list) else [r])
            cnt = collections.Counter()
            for t in flat:
                if t is None: cnt['EMPTY'] += 1
                elif isinstance(t, str): cnt[t] += 1
                elif isinstance(t, dict):
                    ty = t.get('type') or t.get('kind') or '?'
                    if ty == 'PLANT' or t.get('crop'):
                        c = t.get('crop', '?')
                        cnt['WEED' if c == 'WEED' else 'PLANT'] += 1
                        cnt['crop_' + str(c)] += 1
                        if t.get('yield_units', 0) > 0: cnt['RIPE'] += 1
                    else:
                        cnt[str(ty)] += 1
                else: cnt['?'] += 1
            mk = me_obs.get('market') or {}
            inv = mk.get('inventory') or {}
            shed = f.get('shed') or {}
            rows.append(dict(day=day, money=f.get('money'), opp=fo.get('money'),
                             hands=len(f.get('hands') or []), tiles_n=len(flat),
                             occ=dict(cnt), inv={k: inv.get(k) for k in ITEMS},
                             shed=dict(shed), acts=dict(day_acts[day])))
        if SEAT == 0: g.step(act, b.agent(o1))
        else: g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if SEAT == 0 else (f[1]['money'], f[0]['money'])
    return rows, acts, me - op


A, actA, dA = run(DEV + '/vN22a.py')
B, actB, dB = run(DEV + '/vN22c.py')
print('=' * 104)
print('atl132 (seed 683039393, 席位 %d):  vN22a 钱差 %+.0f   vN22c 钱差 %+.0f   Δ %+.0f' % (SEAT, dA, dB, dB - dA))
print('=' * 104)
print('%3s | %9s %9s %7s | %9s %9s %7s | %s' %
      ('日', 'a钱', 'a对手', 'a净', 'c钱', 'c对手', 'c净', '净差 Δ  (c净 − a净)'))
for ra, rb in zip(A, B):
    na, nb = ra['money'] - ra['opp'], rb['money'] - rb['opp']
    star = ' <<<' if abs((nb - na)) > 4000 and ra['day'] >= 1 and abs(nb - na) - abs(
        (B[A.index(ra) - 1]['money'] - B[A.index(ra) - 1]['opp']) - (A[A.index(ra) - 1]['money'] - A[A.index(ra) - 1]['opp'])) > 2500 else ''
    print('%3d | %9.0f %9.0f %+7.0f | %9.0f %9.0f %+7.0f | %+8.0f%s'
          % (ra['day'], ra['money'], ra['opp'], na, rb['money'], rb['opp'], nb, nb - na, star))
json.dump({'a': A, 'b': B, 'dA': dA, 'dB': dB},
          open('/mnt/d/kaggle/data/index/autopsy_atl132_s%d.json' % SEAT, 'w'))
print()
print('=== 全局动作计数 ===')
print('%-22s %8s %8s %8s' % ('动作', 'vN22a', 'vN22c', 'Δ'))
for k in sorted(set(actA) | set(actB), key=lambda x: -(actB.get(x, 0) + actA.get(x, 0))):
    print('%-22s %8d %8d %+8d' % (k, actA.get(k, 0), actB.get(k, 0), actB.get(k, 0) - actA.get(k, 0)))
