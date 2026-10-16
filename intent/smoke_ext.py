# -*- coding: utf-8 -*-
# 0928 新公开 agent 冒烟:对我方包各打 1 局(两席各 1), 数对手每步异常次数 / 空动作次数 / 单步最长耗时 / 终局钱。
#   record_live_pool 会把对手异常静默换成 PASS ⇒ 不先冒烟, 崩溃的对手会被误读成「很弱」。
#   用法: python intent/smoke_ext.py <our_pkg.py> <ext.py> [<ext.py> ...]
import sys, time, traceback, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


OUR = sys.argv[1]
for k, ext in enumerate(sys.argv[2:]):
    for seat in (0, 1):
        A = load(OUR, 'ours_%d_%d' % (k, seat)); B = load(ext, 'ext_%d_%d' % (k, seat))
        for m in (A, B):
            try: m._state.clear()
            except Exception: pass
        mods = {seat: B, 1 - seat: A}
        kagsim.set_shop_schedule(['BAKERY', 'PIZZA_SHOP', 'FARMERS_MARKET', 'YARN_STORE', 'PET_CAFE', 'SMOOTHIE_SHOP', 'ICE_CREAM_SHOP', 'BRUNCH_SPOT'])
        g = kagsim.Game(4242 + seat); err = 0; empty = 0; tmax = 0.0; first = None; ttot = 0.0
        for t in range(719):
            acts = {}
            for s in (0, 1):
                o = g.observe(s); o['step'] = t
                t0 = time.time()
                try:
                    acts[s] = mods[s].agent(o, None)
                except Exception:
                    acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
                    if s == seat:
                        err += 1
                        if first is None: first = (t, traceback.format_exc().strip().splitlines()[-1][:160])
                dt = time.time() - t0
                if s == seat:
                    tmax = max(tmax, dt); ttot += dt
                    a = acts[s] or {}
                    if not a.get('market') and (a.get('farmer') or ['PASS'])[0] == 'PASS' and all((h or ['PASS'])[0] == 'PASS' for h in (a.get('hands') or [])): empty += 1
            g.step(acts[0], acts[1])
        f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
        print('%-40s 席 %d | 异常 %d 步%s | 全空动作 %d 步 | 单步最长 %.2fs 合计 %.0fs | 终局 对手 %.0f vs 我方 %.0f' % (
            ext.split('/')[-1][:40], seat, err, (' 首次 t=%d %s' % first) if first else '', empty, tmax, ttot, f[seat]['money'], f[1 - seat]['money']), flush=True)
