# -*- coding: utf-8 -*-
# 0925: 逐格核对 —— 某局某几天, 续带(按它自己的走位从日初模拟, 与底盘 _r86_next_feed 同法)会喂哪些畜格, vs 实际(h23 结算前 fed_today)喂到了哪些格, vs 我方畜格全集
#   用法: python intent/feed_tiles_vs_tape.py <knife_json> <our_pkg> <d0> <d1>
import sys, json, importlib.util
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
F, PKG, D0, D1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
spec = importlib.util.spec_from_file_location('ours', PKG); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
try: M._corpus_load()
except Exception: pass
MOVES = {'NORTH': (0, -1), 'SOUTH': (0, 1), 'EAST': (1, 0), 'WEST': (-1, 0)}
ACC = ((4, 4), (5, 4), (4, 5), (5, 5))
def tape_feeds(tape, day):
    pos = [(4, 4)]; wheat = [0]; fed = []
    for h in range(24):
        a = tape[day * 24 + h]
        cmds = [a.get('farmer') or ['PASS'], *(a.get('hands') or [])]
        for i, c in enumerate(cmds[:len(pos)]):
            if not c: continue
            p = pos[i]; op = c[0]
            if op in MOVES: dx, dy = MOVES[op]; pos[i] = (max(0, min(9, p[0] + dx)), max(0, min(9, p[1] + dy)))
            elif c[:2] == ['PICKUP', 'WHEAT'] and p in ACC: wheat[i] += int(c[2]) if len(c) > 2 else 1
            elif op == 'FEED': fed.append((p, h, wheat[i] > 0)); wheat[i] = max(0, wheat[i] - 1)
        for o in (a.get('market') or []):
            if o and o[0] == 'HIRE':
                ch = min(ACC, key=lambda q: (pos.count(q), ACC.index(q))); pos.append(ch); wheat.append(0)
    return fed
r = json.load(open(F)); A = r['acts']; acts = [A['0'], A['1']]; me = r['me']
kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed'])
for t in range(719):
    d = t // 24
    if t % 24 == 23 and D0 <= d <= D1:
        o = g.observe(me); fm = o['farms'][me]
        animals = {(x, y): c['animal'][:2] + ('✓' if c.get('fed_today') else '✗') + str(c.get('consecutive_unfed', 0))
                   for y, row in enumerate(fm['tiles']) for x, c in enumerate(row) if isinstance(c, dict) and c.get('animal')}
        rid = None
        for rp in r.get('our_repicks') or []:
            if rp['step'] <= t: rid = rp['to']
        if rid is not None and rid >= 10000: M._corpus_get(rid)
        tape = M._j1_full_route(rid)
        tf = tape_feeds(tape, d)
        tset = {p for p, h, w in tf}
        unfed = sorted(p for p, v in animals.items() if '✗' in v)
        print('d%d 带 %s | 我方畜 %d 头, 实际未喂 %s | 带计划喂的格(去重) %d 个, 未喂格里带计划喂的: %s' % (
            d, rid, len(animals), [(p, animals[p]) for p in unfed], len(tset), [p for p in unfed if p in tset]))
        extra = sorted(p for p in tset if p not in animals)
        if extra: print('     带计划喂但我方该格没有畜:', extra)
    g.step(acts[0][t], acts[1][t])
