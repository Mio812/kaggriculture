# 局面查看: cand vs opp, seed, seat; 在指定 (day,hour) 打印: 我方地图(作物字母+龄, 产出夜莓标 *, 已施肥 f, 今日已浇 w; 动物 C/H/G 喂 f 照 c), 单位位置与本小时动作, 仓库, 市价, 对手地图
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand, opp, seed, seat = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
marks = [tuple(int(v) for v in m.split(':')) for m in sys.argv[5].split(',')]
a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed)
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
        age = d - tt.get('planted_day', d); ch = SYM.get(tt.get('crop'), '?')
        prod = tt.get('crop') == 'STRAWBERRY' and age in (9, 11, 13, 15)
        return '%s%02d%s' % (ch if not prod else ch.lower() if False else ch, age, ('*' if prod else ' ')) [:3] + ('F' if tt.get('fertilized_until_day', -1) >= d else ('w' if tt.get('watered_today') else '-'))
    if k == 'WEED': return ' x  '
    if k in ('PASTURE', 'COOP'): return ' p  '
    return ' ?  '


def show(o, sidx, d, h, A, label):
    f = o['farms'][sidx]; priv = o.get('private') or {}
    units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
    acts = [A.get('farmer')] + list(A.get('hands') or []) if A else []
    upos = collections.defaultdict(list)
    for i, u in enumerate(units): upos[u].append(i)
    print('--- %s d%d h%d 钱 %.0f 雇工 %d | 仓 %s' % (label, d, h, f['money'], len(f.get('hands') or []), {k: v for k, v in (priv.get('shed') or {}).items() if v}))
    for y in range(10):
        row = []
        for x in range(10):
            c = cell(f['tiles'][y][x], d)
            if (x, y) in upos: c = c[:3] + '@'
            row.append(c)
        print('   ' + ' '.join(row))
    if acts:
        print('   单位: ' + '  '.join('u%d@%s:%s%s' % (i, units[i], (acts[i] or ['?'])[0][:4], ('' if len(acts[i] or []) < 2 else str(acts[i][1])[:3])) for i in range(min(len(units), len(acts)))))
        inv = priv.get('inventories') or []
        print('   手上: ' + '  '.join('u%d %s' % (i, {k: v for k, v in (inv[i] or {}).items() if v}) for i in range(len(inv)) if inv[i] and any(inv[i].values())))


for si in range(720):
    d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
    if (d, h) in marks:
        px = (o0.get('market') or {}).get('prices') or {}
        print('===== d%d h%d 市价 %s 商店 %s' % (d, h, {k: round(float(v)) for k, v in px.items() if k in ('STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG', 'FERTILIZER')}, (o0.get('town') or {}).get('unlocked_shops')))
        show(o0 if seat == 0 else o1, seat, d, h, A0 if seat == 0 else A1, '我(%s)' % cand)
        show(o1 if seat == 0 else o0, 1 - seat, d, h, None, '对(%s)' % opp)
    g.step(A0, A1)
