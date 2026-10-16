# -*- coding: utf-8 -*-
# 0925: 本机单进程逐步耗时(与天梯日志 kaggle competitions logs 的 duration 同口径: 只计我方 agent 调用)
#   目的: 估计 Kaggle 与本机的速度比 ⇒ 线上第 144/216 步再选在 J1C_BUDGET 内能评估多少候选(本地闸门是否高估判断层)
#   用法: OPP=<对手包> python intent/step_timing.py <our_pkg> [seed] [idx]
import os, sys, time, json, random, itertools, importlib.util, statistics as st
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
OUR = sys.argv[1]; OPP = os.environ['OPP']; IDX = int(sys.argv[2]) if len(sys.argv) > 2 else 0
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
rng = random.Random(int(os.environ.get('GRID_SEED', '924'))); jobs = []; idx = 0
for a, b in itertools.product(SHOPS, SHOPS):
    for k in range(2):
        shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '4000001')) + idx
        jobs.append((idx, seed, shops, idx % 2)); idx += 1
_, seed, shops, opp_seat = jobs[IDX]; me = 1 - opp_seat
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
A = load(OUR, 'ours'); B = load(OPP, 'opp'); mods = {me: A, opp_seat: B}
kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); dur = []
for t in range(719):
    acts = {}
    for s in (0, 1):
        o = g.observe(s); o['step'] = t
        t0 = time.perf_counter(); acts[s] = mods[s].agent(o, None); dt = time.perf_counter() - t0
        if s == me: dur.append(dt)
    g.step(acts[0], acts[1])
reps = [{k: x.get(k) for k in ('step', 'cands', 'evaluated', 'secs')} for x in ((getattr(A, '_J1', None) or {}).get('repicks') or [])]
d = dur
print('本机单进程: 总 %.1f s · 中位 %.4f s · p99 %.4f s · step0 %.2f s' % (sum(d), st.median(d), sorted(d)[int(0.99 * len(d))], d[0]))
print('再选步耗时:', {t: round(d[t], 2) for t in (144, 216, 288, 360)})
print('再选记录:', reps)
