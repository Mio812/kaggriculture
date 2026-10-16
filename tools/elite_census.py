# 精英普查: 金池里 rating>=2000 席位的逐日轨迹中位数(钱/莓/畜/卖单构成)
# 目的: 给 vN1 底座一条「精英中位参照轨迹」(不用全体众数 - USER 分层教义)
import csv, json, os, sys
from collections import defaultdict

POOL = '/mnt/d/kaggle/data/gold_pool'
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
rows = [r for r in csv.DictReader(open(POOL + '/gold_manifest.csv'))
        if r['tape_cand'] == '1' and r['replay'] == '1']
rows.sort(key=lambda r: (r['date'], float(r['rating'])), reverse=True)   # 新鲜优先
money_by_day = defaultdict(list); straw_by_day = defaultdict(list); anim_by_day = defaultdict(list)
sells = defaultdict(lambda: defaultdict(int)); n_seats = 0
for r in rows[:N]:
    fp = POOL + '/replays/%s.json' % r['episode_id']
    try:
        rep = json.load(open(fp))
    except Exception:
        continue
    ti = int(r['seat'])
    n_seats += 1
    for si, st in enumerate(rep['steps'][1:]):   # 同上: si 即引擎步
        d = si // 24
        a = st[ti].get('action')
        if isinstance(a, dict):
            for m in a.get('market') or []:
                if m and m[0] == 'SELL' and d <= 14:
                    sells[d][m[1]] += (m[2] if len(m) > 2 else 1)
        if si % 24 == 23:
            farm = st[0]['observation']['farms'][ti]
            money_by_day[d].append(farm['money'])
            ns = na = 0
            for row_ in farm['tiles']:
                for t in row_:
                    if isinstance(t, dict):
                        if t.get('crop') == 'STRAWBERRY': ns += 1
                        elif t.get('animal'): na += 1
            straw_by_day[d].append(ns); anim_by_day[d].append(na)

def med(v):
    v = sorted(v); return v[len(v) // 2] if v else 0
print('精英席位样本:', n_seats)
print('day 钱中位  莓中位 畜中位 | 卖单(单位/席): 麦 肥 奶 毛 蛋 莓 瓜')
for d in range(15):
    s = sells[d]
    print('%3d %7.0f %5.1f %5.1f | %5.1f %4.1f %4.1f %4.1f %4.1f %4.1f %4.1f' % (
        d, med(money_by_day[d]), med(straw_by_day[d]), med(anim_by_day[d]),
        s.get('WHEAT', 0) / n_seats, s.get('FERTILIZER', 0) / n_seats, s.get('MILK', 0) / n_seats,
        s.get('WOOL', 0) / n_seats, s.get('EGG', 0) / n_seats, s.get('STRAWBERRY', 0) / n_seats, s.get('MELON', 0) / n_seats))
for d in (17, 20, 23, 26, 29):
    print('%3d %7.0f %5.1f %5.1f' % (d, med(money_by_day[d]), med(straw_by_day[d]), med(anim_by_day[d])))
