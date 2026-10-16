# -*- coding: utf-8 -*-
# 步骤 1:从金池扒【开局死路线】(Segment 0 = 前 144 步 = d0-d6)。
#
# 依据(0909u 读 yhay81 policy.cpp):2396 血统的 segment_0 是【唯一一条固定路线, 不分支】,
#   因为头 6 天几乎不受对手干扰(第一家店 d3 才开)。它的路线来自公开顶尖回放的动作历史。
# 我们照做:金池 739 局里挑赢家席位、按终局 bank 排序, 截前 144 步。
import os, sys, json, csv, glob, collections

G = '/mnt/d/kaggle/data/gold_pool'
OUT = '/mnt/d/kaggle/data/index/openings_full'
N_TOP = int(sys.argv[1]) if len(sys.argv) > 1 else 8

rows = list(csv.DictReader(open(os.path.join(G, 'gold_library_candidates.csv'))))
print('候选表 %d 行' % len(rows))
# 只要赢的、且回放在盘的
cand = []
for r in rows:
    try:
        if int(r.get('won', 0)) != 1: continue
        f = r.get('file') or os.path.join(G, 'replays', r['episode_id'] + '.json')
        if not os.path.exists(f): continue
        cand.append((float(r['bank']), int(r['rating']), int(r['seat']), f, r))
    except Exception:
        continue
cand.sort(key=lambda x: -x[0])
print('赢家且回放在盘: %d 局;bank 区间 %.0f ~ %.0f' % (len(cand), cand[-1][0], cand[0][0]) if cand else '无')

os.makedirs(OUT, exist_ok=True)
made = []
seen_team = set()
for bank, rating, seat, f, r in cand:
    if len(made) >= N_TOP: break
    if r['team'] in seen_team: continue          # 每支队只取最好的一条, 保多样性
    try:
        d = json.load(open(f))
    except Exception as e:
        print('  跳过 %s: %s' % (os.path.basename(f), e)); continue
    steps = d.get('steps') or []
    if len(steps) < 719: continue
    acts = []
    ok = True
    for t in range(719):
        try:
            a = steps[t + 1][seat].get('action')   # 同上: 前移一步
        except Exception:
            a = None
        if not isinstance(a, dict):
            ok = False; break
        acts.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    if not ok or len(acts) != 719: continue
    seen_team.add(r['team'])
    nm = 'open_%s_s%d.json' % (r['episode_id'], seat)
    meta = {'episode': r['episode_id'], 'seat': seat, 'team': r['team'], 'rating': rating,
            'bank': bank, 'opp_bank': float(r.get('opp_bank') or 0),
            'shops_prefix': r.get('prefix', ''), 'n_shops': r.get('n_shops', ''),
            'acts': acts}
    json.dump(meta, open(os.path.join(OUT, nm), 'w'))
    # 画像
    c = collections.Counter()
    for a in acts:
        for op in [a['farmer']] + a['hands']:
            if op: c[op[0]] += 1
        for mo in a['market']:
            if mo: c['MKT_' + mo[0]] += 1
    mv = sum(c[k] for k in ('NORTH', 'SOUTH', 'EAST', 'WEST'))
    pr = sum(v for k, v in c.items() if k not in ('NORTH', 'SOUTH', 'EAST', 'WEST', 'PASS')
             and not k.startswith('MKT_'))
    made.append(nm)
    print('  %-26s rating %4d  bank %7.0f  店前缀 %-24s | 前144步: 移动 %3d 生产 %3d PASS %3d 雇 %2d 种 %2d'
          % (nm, rating, bank, (r.get('prefix') or '')[:24], mv, pr, c['PASS'], c['MKT_HIRE'], c['PLANT']))
print()
print('=> 落地 %d 条开局到 %s' % (len(made), OUT))
