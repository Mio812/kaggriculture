# -*- coding: utf-8 -*-
# 0925: h23 上锁局里, 用裸底盘(= 锁定期我方行为)对对手录带整局重放, 找双方农场第一次出现 >TOL 格不同的步, 与胜负
#   用法: python intent/first_diverge.py <live_dir> <bare_pkg> [TOL]
import sys, os, json, glob, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
D, PKG = sys.argv[1], sys.argv[2]; TOL = int(sys.argv[3]) if len(sys.argv) > 3 else 0
def cellj(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'))
rows = []
for f in sorted(glob.glob(D.rstrip('/') + '/*.json')):
    r = json.load(open(f)); ml = r.get('our_mlock') or []
    if not any(x['act'] == 'lock' for x in ml) or any(x['act'] == 'unlock' for x in ml): continue   # 只看锁到终局的局
    spec = importlib.util.spec_from_file_location('bare', PKG); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
    opp = r['seat']; me = 1 - opp; tape = r['tape']
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed']); first = None; money = None
    for t in range(719):
        if t % 24 == 0 and t >= 144 and first is None:
            fm = g.observe(0)['farms']
            nd = sum(1 for y in range(10) for x in range(10) if cellj(fm[me]['tiles'][y][x]) != cellj(fm[opp]['tiles'][y][x]))
            if nd > TOL: first = t
        o = g.observe(me); o['step'] = t; a = M.agent(o, None)
        g.step(*((a, tape[t]) if me == 0 else (tape[t], a)))
    fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    rows.append((first, fm[me]['money'] - fm[opp]['money'], 1 - int(r['won'])))
c = collections.Counter((('>=' + str(x[0] // 24)) if x[0] is not None else 'never') for x in rows)
print('%s 锁到终局 %d 局 | 首次分叉日(>%d 格, 每日 h0 检查): %s' % (D.rstrip('/').split('/')[-1], len(rows), TOL, sorted(c.items(), key=lambda kv: (kv[0] == 'never', kv[0]))))
for key in sorted(set(k for k in c)):
    G = [x for x in rows if ((('>=' + str(x[0] // 24)) if x[0] is not None else 'never') == key)]
    print('   %-7s %3d 局: h23 胜 %d | 重放钱差中位 %+.0f' % (key, len(G), sum(x[2] for x in G), sorted(x[1] for x in G)[len(G) // 2]))
