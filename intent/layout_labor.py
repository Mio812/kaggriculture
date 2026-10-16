# -*- coding: utf-8 -*-
# 0928 队友发现「2700+ 队伍牧场不规则 = 直接按移动动作规划」:量化 布局 × 工时。
#   对每局每席:d6/d12/d20 的 牧场/鸡舍/畜/作物 格数与离仓距离(曼哈顿, 到最近仓格)、畜栏连通块数、外接框填充率;
#   逐日单位动作构成(只数实际存在的单位):走路 / 空转 / 生产, 以及 d1-28 每单位每天的生产动作数。
#   用法: python intent/layout_labor.py top <manifest.csv> <min_score_lo> <min_score_hi> <N>   # 日包顶端局(双方都在分数段)
#         python intent/layout_labor.py sub <sub_id[,sub_id...]> <N>                              # 我方天梯局(只看我方席位)
import sys, os, json, csv, collections, multiprocessing as mp

SHED = ((4, 4), (5, 4), (4, 5), (5, 5))
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
DAYS = (6, 12, 20)


def dshed(x, y):
    return min(abs(x - a) + abs(y - b) for a, b in SHED)


def comps(cells):
    S = set(cells); seen = set(); n = 0
    for c in cells:
        if c in seen: continue
        n += 1; st = [c]; seen.add(c)
        while st:
            x, y = st.pop()
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nb in S and nb not in seen: seen.add(nb); st.append(nb)
    return n


def layout(f):
    pen, crop = [], []
    nanim = 0
    for y, row in enumerate(f['tiles']):
        for x, t in enumerate(row):
            if not isinstance(t, dict): continue
            k = t.get('kind')
            if k in ('PASTURE', 'COOP'):
                pen.append((x, y)); nanim += 1 if t.get('animal') else 0
            elif k == 'PLANT' or t.get('crop'):
                crop.append((x, y))
    r = {'pen': len(pen), 'anim': nanim, 'crop': len(crop)}
    if pen:
        xs = [p[0] for p in pen]; ys = [p[1] for p in pen]
        r['pen_d'] = sum(dshed(*p) for p in pen) / len(pen)
        r['pen_comp'] = comps(pen)
        r['pen_fill'] = len(pen) / ((max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1))
    if crop:
        r['crop_d'] = sum(dshed(*p) for p in crop) / len(crop)
    return r


def one(args):
    path, seats, tag = args
    try:
        J = json.load(open(path))
    except Exception as e:
        return None
    ST = J['steps']
    if len(ST) < 700: return None
    names = (J.get('info') or {}).get('TeamNames') or ['?', '?']
    out = []
    for s in seats:
        rec = {'tag': tag, 'ep': J.get('id') or os.path.basename(path), 'team': names[s] if s < len(names) else '?', 'seat': s,
               'money': ST[-1][s].get('reward')}
        for d in DAYS:
            rec['L%d' % d] = layout(ST[d * 24][0]['observation']['farms'][s])
        mv = idle = prod = 0; units_h = 0; per_day = []; ops = collections.Counter()
        g = ST[12 * 24][0]['observation']['farms'][s]['tiles']                 # d12 格图:C 牛 S 羊 G 鹅 p 空牧场 o 空鸡舍 · 麦 w 萝卜 r 番茄 t 莓 b 瓜 m · 草 x · 空 . · 锁 #
        sym = {'COW': 'C', 'SHEEP': 'S', 'GOOSE': 'G'}
        csym = {'WHEAT': 'w', 'CARROT': 'r', 'TOMATO': 't', 'STRAWBERRY': 'b', 'MELON': 'm'}
        adj = n_an = 0                                                          # 畜格四邻有麦的占比(饲料就地)
        for y, row in enumerate(g):
            for x, t in enumerate(row):
                if isinstance(t, dict) and t.get('animal'):
                    n_an += 1
                    if any(0 <= y + dy < len(g) and 0 <= x + dx < len(g[0]) and isinstance(g[y + dy][x + dx], dict) and g[y + dy][x + dx].get('crop') == 'WHEAT'
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))): adj += 1
        rec['wheat_adj12'] = adj / n_an if n_an else None
        rows = []
        for y, row in enumerate(g):
            line = ''
            for x, t in enumerate(row):
                if (x, y) in SHED: line += '@'; continue
                if t is None: line += '.'; continue
                if not isinstance(t, dict): line += '#'; continue
                k = t.get('kind')
                if t.get('animal'): line += sym.get(t['animal'], 'A')
                elif k == 'PASTURE': line += 'p'
                elif k == 'COOP': line += 'o'
                elif k == 'WEED': line += 'x'
                elif k == 'LOCKED': line += '#'
                elif t.get('crop'): line += csym.get(t['crop'], '?')
                else: line += '?'
            rows.append(line)
        rec['map12'] = rows
        for d in range(1, 29):
            dm = di = dp = du = 0
            for t in range(d * 24, d * 24 + 24):
                if t + 1 >= len(ST): break
                ob = ST[t][0]['observation']['farms'][s]
                nu = 1 + len(ob.get('hands') or [])
                a = ST[t + 1][s].get('action') or {}
                cmds = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
                cmds = cmds[:nu] + [['PASS']] * max(0, nu - len(cmds))
                for c in cmds:
                    op = (c or ['PASS'])[0] if isinstance(c, list) else 'PASS'
                    if op in MOVES: dm += 1
                    elif op in (None, 'PASS'): di += 1
                    else: dp += 1
                    if 7 <= d < 21: ops[op if op not in MOVES else 'MOVE'] += 1
                du += nu
            mv += dm; idle += di; prod += dp; units_h += du
            per_day.append((dm, di, dp, du))
        rec['move'] = mv; rec['idle'] = idle; rec['prod'] = prod; rec['uh'] = units_h
        rec['per_day'] = per_day; rec['ops'] = dict(ops)
        out.append(rec)
    return out


if __name__ == '__main__':
    mode = sys.argv[1]; jobs = []
    if mode == 'top':
        man, lo, hi, N = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
        rows = [r for r in csv.DictReader(open(man)) if lo <= float(r['min_score']) < hi]
        rows = sorted(rows, key=lambda r: -float(r['min_score']))[:N]
        for r in rows:
            p = '/mnt/d/kaggle/data/daily/%s.json' % r['episode_id']
            if os.path.exists(p): jobs.append((p, (0, 1), 'top%d-%d' % (lo, hi)))
    else:
        N = int(sys.argv[3])
        for sub in sys.argv[2].split(','):                                  # 多个提交用逗号分隔(同底盘各版本合并看)
            rows = json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))[:N]
            for r in rows:
                p = '/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, r['ep'])
                if not os.path.exists(p): continue
                jobs.append((p, None, 'ours', r))
        # 我方席位:按终局 reward 对
        fixed = []
        for p, _, tag, r in jobs:
            with open(p) as fh:
                J = json.load(fh)
            rw = [J['steps'][-1][s].get('reward') or 0 for s in (0, 1)]
            me = 0 if abs(rw[0] - r['my_reward']) < 1 else 1
            fixed.append((p, (me,), tag + ('_W' if r['my_reward'] > r['opp_reward'] else '_L') + ('_hi' if r['opp_score'] >= 2400 else '_lo')))
            del J
        jobs = fixed
    with mp.Pool(int(os.environ.get('NPROC', '6')), maxtasksperchild=4) as pool:
        R = [x for rr in pool.map(one, jobs, chunksize=1) if rr for x in rr]
    tagout = os.environ.get('TAG', mode + '_' + '_'.join(sys.argv[2:]).replace('/', '_'))
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_layout_%s.json' % tagout[-60:], 'w'))
    by = collections.defaultdict(list)
    for r in R: by[r['tag']].append(r)
    for tag, rs in sorted(by.items()):
        n = len(rs)
        def m(f):
            v = [f(r) for r in rs]; v = [x for x in v if x is not None]
            return sum(v) / len(v) if v else float('nan')
        print('== %s  n=%d  终局钱均 %.0f' % (tag, n, m(lambda r: r['money'])))
        for d in DAYS:
            print('   d%-2d 畜栏 %.1f(畜 %.1f)离仓 %.2f 连通块 %.2f 框填充 %.2f | 作物格 %.1f 离仓 %.2f' % (
                d, m(lambda r: r['L%d' % d]['pen']), m(lambda r: r['L%d' % d]['anim']), m(lambda r: r['L%d' % d].get('pen_d')),
                m(lambda r: r['L%d' % d].get('pen_comp')), m(lambda r: r['L%d' % d].get('pen_fill')),
                m(lambda r: r['L%d' % d]['crop']), m(lambda r: r['L%d' % d].get('crop_d'))))
        tot = lambda r: r['move'] + r['idle'] + r['prod']
        print('   d1-28 单位小时 %.0f | 走路 %.1f%% 空转 %.1f%% 生产 %.1f%% | 生产动作/局 %.0f' % (
            m(lambda r: r['uh']), 100 * m(lambda r: r['move'] / max(1, tot(r))), 100 * m(lambda r: r['idle'] / max(1, tot(r))),
            100 * m(lambda r: r['prod'] / max(1, tot(r))), m(lambda r: r['prod'])))
        allops = sorted({k for r in rs for k in r['ops']}, key=lambda k: -sum(r['ops'].get(k, 0) for r in rs))
        print('   d12 畜格四邻有麦 %.0f%%' % (100 * m(lambda r: r.get('wheat_adj12'))))
        print('   d7-20 每天操作:', ' '.join('%s %.1f' % (k, m(lambda r: r['ops'].get(k, 0) / 14.0)) for k in allops))
        if os.environ.get('MAPS'):
            for r in rs[:int(os.environ['MAPS'])]:
                print('   -- %s 席 %d %s 终局 %s' % (r['ep'], r['seat'], r['team'], r['money']))
                for line in r['map12']: print('      ' + line)
        for a, b in ((1, 7), (7, 14), (14, 21), (21, 28)):
            sl = lambda r: [r['per_day'][i] for i in range(a - 1, b - 1)]
            print('     d%2d-%2d 单位小时/天 %.0f 走路 %.1f%% 生产/天 %.0f' % (
                a, b, m(lambda r: sum(x[3] for x in sl(r)) / (b - a)),
                100 * m(lambda r: sum(x[0] for x in sl(r)) / max(1, sum(x[0] + x[1] + x[2] for x in sl(r)))),
                m(lambda r: sum(x[2] for x in sl(r)) / (b - a))))
