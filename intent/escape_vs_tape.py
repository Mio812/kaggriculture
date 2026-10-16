# -*- coding: utf-8 -*-
# 0925: 出逃当天, 续带(再选选中的语料带)原本的 FEED 与我方实际执行的 FEED 对比 —— 分清「带本身不喂」还是「底盘反应层改掉了带的喂食」
#   用法: python intent/escape_vs_tape.py <knife_dir> <our_pkg> [max_games]
import sys, json, glob, os, collections, importlib.util
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D, PKG = sys.argv[1], sys.argv[2]; MAXG = int(sys.argv[3]) if len(sys.argv) > 3 else 40
spec = importlib.util.spec_from_file_location('ours', PKG); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
try: M._corpus_load()
except Exception as e: print('corpus_load', e)
def feeds(a):
    return [i for i, w in enumerate([a.get('farmer') or []] + list(a.get('hands') or [])) if w and w[0] == 'FEED']
tot = collections.Counter(); shown = 0
for f in sorted(glob.glob(os.path.join(D, 'knife_*.json')))[:400]:
    r = json.load(open(f)); A = r['acts']; acts = [A['0'], A['1']]; me = r['me']
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed']); evs = []
    for t in range(719):
        if t % 24 == 23 and t >= 144:
            o = g.observe(me); fm = o['farms'][me]
            for y, row in enumerate(fm['tiles']):
                for x, c in enumerate(row):
                    if isinstance(c, dict) and c.get('animal') == 'SHEEP' and c.get('consecutive_unfed', 0) >= 1 and not c.get('fed_today'):
                        evs.append((t // 24, x, y))
        g.step(acts[0][t], acts[1][t])
    kagsim.set_shop_schedule([])
    if not evs: continue
    reps = r.get('our_repicks') or []
    for day, x, y in evs:
        rid = None
        for rp in reps:
            if rp['step'] <= day * 24: rid = rp['to']
        tape = None
        try:
            if rid is not None and rid >= 10000: M._corpus_get(rid)
            tape = M._j1_full_route(rid) if rid is not None else None
        except Exception as e:
            print('   取带失败', rid, repr(e)[:80]); tape = None
        tf = af = 0
        for t in range((day - 1) * 24, day * 24):
            af += len(feeds(acts[me][t]))
            if tape: tf += len(feeds(tape[t]))
        tot['events'] += 1; tot['tape_feeds'] += tf; tot['actual_feeds'] += af
        if shown < 12:
            print('  %s 钱差 %+6.0f 逃 d%d 羊@(%d,%d) | 带 %s 前两天 FEED: 带 %d 次 / 实际 %d 次' % (os.path.basename(f), r['margin_me'], day, x, y, rid, tf, af)); shown += 1
    if tot['events'] >= MAXG * 3: break
print('合计: 羊出逃事件 %d | 出逃前一天 FEED 总数 带 %d / 实际 %d' % (tot['events'], tot['tape_feeds'], tot['actual_feeds']))
