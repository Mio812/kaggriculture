# -*- coding: utf-8 -*-
# 0929 USER「我们从高分选手那也没学到根本的知识」:检验一个「为什么」假设 —— 顶端选手的畜群扩张跟着当局需求(已开店)走, 并避开对手的产品。
#   需求:第 12 天前开的 4 家店 → 蛋需求(面包房 + 早午餐)/ 奶需求(披萨 + 冰淇淋 + 奶昔)/ 毛需求(毛线店 ×2)。
#   行为:第 15 天 0 时各席的 鹅 / 牛 / 羊 数;对手第 9 天的同种畜数(看是否避让)。
#   用法: python intent/demand_follow.py top <manifest.csv> <N>   |   python intent/demand_follow.py sub <sub,...> <N>
import sys, os, json, csv, collections, multiprocessing as mp

EGG = {'BAKERY': 1, 'BRUNCH_SPOT': 1}; MILK = {'PIZZA_SHOP': 1, 'ICE_CREAM_SHOP': 1, 'SMOOTHIE_SHOP': 1}; WOOL = {'YARN_STORE': 2}


def herd(ob, s):
    c = collections.Counter()
    for row in ob['farms'][s]['tiles']:
        for x in row:
            if isinstance(x, dict) and x.get('animal'): c[x['animal']] += 1
    return c


def one(args):
    path, seats, tag = args
    try: J = json.load(open(path))
    except Exception: return []
    ST = J['steps']
    if len(ST) < 400: return []
    shops = ST[12 * 24][0]['observation']['town']['unlocked_shops'][:4]
    dem = {'GOOSE': sum(EGG.get(x, 0) for x in shops), 'COW': sum(MILK.get(x, 0) for x in shops), 'SHEEP': sum(WOOL.get(x, 0) for x in shops)}
    out = []
    for s in seats:
        h15 = herd(ST[15 * 24][0]['observation'], s); h9 = herd(ST[9 * 24][0]['observation'], s)
        o9 = herd(ST[9 * 24][0]['observation'], 1 - s)
        out.append({'tag': tag, 'dem': dem, 'h15': dict(h15), 'h9': dict(h9), 'o9': dict(o9), 'money': ST[-1][s].get('reward')})
    return out


if __name__ == '__main__':
    mode = sys.argv[1]; jobs = []
    if mode == 'top':
        rows = list(csv.DictReader(open(sys.argv[2])))[:int(sys.argv[3])]
        jobs = [('/mnt/d/kaggle/data/daily/%s.json' % r['episode_id'], (0, 1), 'top') for r in rows if os.path.exists('/mnt/d/kaggle/data/daily/%s.json' % r['episode_id'])]
    else:
        for sub in sys.argv[2].split(','):
            rows = json.load(open('/mnt/d/kaggle/data/ladder_%s/rows.json' % sub))[:int(sys.argv[3])]
            for r in rows:
                p = '/mnt/d/kaggle/data/ladder_%s/%s.json' % (sub, r['ep'])
                if not os.path.exists(p): continue
                J = json.load(open(p)); rw = [J['steps'][-1][s].get('reward') or 0 for s in (0, 1)]
                me = 0 if abs(rw[0] - r['my_reward']) < 1 else 1
                jobs.append((p, (me, 1 - me), 'ours'))                       # 我方席在前, 对手席在后(对手席也记, 作人群对照)
                del J
    with mp.Pool(int(os.environ.get('NPROC', '6')), maxtasksperchild=4) as pool:
        R = [x for rr in pool.map(one, jobs, chunksize=1) for x in rr]
    if mode != 'top':                                                          # 拆成我方 / 我方的天梯对手
        for i, r in enumerate(R): r['tag'] = 'ours' if i % 2 == 0 else 'ladder_opp'
    json.dump(R, open('/mnt/d/kaggle/data/analysis/_demand_follow_%s.json' % os.environ.get('TAG', mode), 'w'))
    for tag in sorted({r['tag'] for r in R}):
        rs = [r for r in R if r['tag'] == tag]
        print('==== %s  %d 席' % (tag, len(rs)))
        for a, nm in (('GOOSE', '鹅←蛋需求'), ('COW', '牛←奶需求'), ('SHEEP', '羊←毛需求')):
            by = collections.defaultdict(list)
            for r in rs: by[min(r['dem'][a], 2)].append(r['h15'].get(a, 0))
            cells = ' | '.join('需求 %d%s: %.1f 只 (n=%d)' % (k, '+' if k == 2 else '', sum(v) / len(v), len(v)) for k, v in sorted(by.items()))
            print('  %s  %s' % (nm, cells))
        # 避让:对手第 9 天该畜 ≥ 4 时, 本席第 15 天该畜数 vs 对手少时
        for a in ('GOOSE', 'COW', 'SHEEP'):
            hi = [r['h15'].get(a, 0) for r in rs if r['o9'].get(a, 0) >= 4]; lo = [r['h15'].get(a, 0) for r in rs if r['o9'].get(a, 0) < 2]
            if hi and lo: print('  避让 %s: 对手 d9 ≥4 时本席 d15 %.1f 只 (n=%d) | 对手 d9 <2 时 %.1f 只 (n=%d)' % (a, sum(hi) / len(hi), len(hi), sum(lo) / len(lo), len(lo)))
        tot = [sum(r['h15'].values()) for r in rs]
        print('  d15 畜总数均 %.1f | d9 %.1f' % (sum(tot) / len(tot), sum(sum(r['h9'].values()) for r in rs) / len(rs)))
