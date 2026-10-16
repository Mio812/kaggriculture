# -*- coding: utf-8 -*-
# 0925: 用 kagsim_tel2(畜产品计数器)重放 knife_anatomy 记下的双方逐步动作(纯录带对放, 逐美元复现), 数 封顶丢失 / 出逃 / 照料加成丢失 / 肥未收
#   用法: python intent/knife_caploss.py <knife_dir> [...]
import sys, json, glob, os
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
AN = ['GOOSE', 'COW', 'SHEEP']
for d in sys.argv[1:]:
    rows = []
    for f in sorted(glob.glob(os.path.join(d, 'knife_*.json'))):
        r = json.load(open(f)); A = r['acts']; a0 = A['0'] if isinstance(A, dict) else A[0]; a1 = A['1'] if isinstance(A, dict) else A[1]
        kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed'])
        for t in range(719): g.step(a0[t], a1[t])
        fm = g.observe(0)['farms']; kagsim.set_shop_schedule([])
        ok = abs(fm[0]['money'] - r['money_final'][0]) < 0.5 and abs(fm[1]['money'] - r['money_final'][1]) < 0.5
        me = r['me']; T = [g.telemetry(0), g.telemetry(1)]
        rows.append({'m': r['margin_me'], 'ok': ok, 'me': {k: dict(T[me][k]) for k in ('animal_cap_lost', 'animal_escaped', 'animal_bonus_lost')} | {'fert_lost': T[me]['fert_lost']},
                     'op': {k: dict(T[1 - me][k]) for k in ('animal_cap_lost', 'animal_escaped', 'animal_bonus_lost')} | {'fert_lost': T[1 - me]['fert_lost']}})
    print('==== %s: %d 局, 录带重放逐美元复现 %d' % (os.path.basename(d.rstrip('/')), len(rows), sum(x['ok'] for x in rows)))
    for nm, G in (('刀锋负', [x for x in rows if -3000 <= x['m'] < 0]), ('刀锋胜', [x for x in rows if 0 < x['m'] <= 3000]), ('全体', rows)):
        n = max(1, len(G)); out = []
        for k in ('animal_cap_lost', 'animal_escaped', 'animal_bonus_lost'):
            out.append('%s ' % k.replace('animal_', '') + ' '.join('%s %.1f/%.1f' % (a[:2], sum(x['me'][k][a] for x in G) / n, sum(x['op'][k][a] for x in G) / n) for a in AN))
        out.append('肥未收 %.1f/%.1f' % (sum(x['me']['fert_lost'] for x in G) / n, sum(x['op']['fert_lost'] for x in G) / n))
        print('  %s(%d, 我/对手): ' % (nm, len(G)) + ' | '.join(out))
