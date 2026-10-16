# 天梯回放局面查看: python situ_replay.py EPISODE.json d:h,d:h  → 双方地图(作物字母+龄, 产出夜 *, F/w 标记; 动物 C/H/G 存货 喂 照), 我方单位动作与手上货, 仓库, 市价
import json, sys, collections
path = sys.argv[1]; marks = [tuple(int(v) for v in m.split(':')) for m in sys.argv[2].split(',')]
rep = json.load(open(path)); names = rep['info'].get('TeamNames') or []; steps = rep['steps']
me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0)
SYM = {'WHEAT': 'w', 'STRAWBERRY': 'S', 'MELON': 'M', 'CARROT': 'c', 'TOMATO': 't'}


def cell(tt, d):
    if tt is None: return ' .  '
    if tt == 'LOCKED': return '####'
    if not isinstance(tt, dict): return ' ?  '
    if tt.get('animal'):
        ch = {'COW': 'C', 'SHEEP': 'H', 'GOOSE': 'G'}[tt['animal']]
        return '%s%d%s%s' % (ch, tt.get('yield_units', 0), 'f' if tt.get('fed_today') else '-', 'c' if tt.get('cared_today') else '-')
    k = tt.get('kind')
    if k == 'PLANT':
        age = d - tt.get('planted_day', d); ch = SYM.get(tt.get('crop'), '?'); prod = tt.get('crop') == 'STRAWBERRY' and age in (9, 11, 13, 15)
        return '%s%02d%s' % (ch, age, '*' if prod else ' ') + ('F' if tt.get('fertilized_until_day', -1) >= d else ('w' if tt.get('watered_today') else '-'))
    if k == 'WEED': return ' x  '
    if k in ('PASTURE', 'COOP'): return ' p  '
    return ' ?  '


for d, h in marks:
    t = d * 24 + h
    if t + 1 >= len(steps): continue
    o = steps[t][0]['observation']; px = (o.get('market') or {}).get('prices') or {}
    print('===== %s d%d h%d 市价 %s 商店 %s' % (path[-14:-5], d, h, {k: round(float(v)) for k, v in px.items() if k in ('STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT')}, (o.get('town') or {}).get('unlocked_shops')))
    for seat, label in ((me, '我'), (1 - me, '对 ' + str(names[1 - me])[:16])):
        f = o['farms'][seat]; priv = steps[t][seat]['observation'].get('private') or {}; A = steps[t + 1][seat].get('action') or {}
        units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]; acts = [A.get('farmer')] + list(A.get('hands') or [])
        upos = collections.defaultdict(list)
        for i, u in enumerate(units): upos[u].append(i)
        weeds = sum(1 for row in f['tiles'] for tt in row if isinstance(tt, dict) and tt.get('kind') == 'WEED'); empt = sum(1 for row in f['tiles'] for tt in row if tt is None)
        print('--- %s 钱 %.0f 雇工 %d 杂草 %d 空格 %d | 仓 %s' % (label, f['money'], len(f.get('hands') or []), weeds, empt, {k: v for k, v in (priv.get('shed') or {}).items() if v}))
        for y in range(10):
            print('   ' + ' '.join((cell(f['tiles'][y][x], d)[:3] + '@') if (x, y) in upos else cell(f['tiles'][y][x], d) for x in range(10)))
        print('   动作: ' + '  '.join('u%d:%s' % (i, (acts[i] or ['?'])[0][:4]) for i in range(min(len(units), len(acts)))))
