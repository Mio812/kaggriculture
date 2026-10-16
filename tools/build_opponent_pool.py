# 真实对手池: 从 episodes.csv 按分段抽真实玩家 -> parquet 提回放 -> 磁带化
# USER 0904:「要结合真正的对战环境进行训练,不要在本地欺骗」
# 分段 = 我们实际会遇到的天梯邻域: B1[900,1300) B2[1300,1700) B3[1700,2100) B4[2100+)
import csv, json, os, gzip, base64, re
import pyarrow.parquet as pq

RAW = '/home/mio/kaggriculture/ep0901'
POOL = '/mnt/d/kaggle/data/opp_pool'
DEV = '/home/mio/kaggriculture/dev'
PATCH_DATE = '2026-08-28'
BANDS = [(900, 1300, 'B1'), (1300, 1700, 'B2'), (1700, 2100, 'B3'), (2100, 9999, 'B4')]
PER_BAND = 6
os.makedirs(POOL, exist_ok=True)

import pyarrow.parquet as _pq
_avail = set(_pq.read_table(RAW + '/replays_2026-08.parquet', columns=['episode_id'])['episode_id'].to_pylist())
rows = [r for r in csv.DictReader(open(RAW + '/episodes.csv')) if int(r['episode_id']) in _avail]
rows.sort(key=lambda r: r['create_time'], reverse=True)   # 新鲜优先(仅parquet实有)
picked = {b[2]: [] for b in BANDS}
seen_team = set()
for r in rows:
    if r['create_time'] < PATCH_DATE: continue
    try:
        rt = [float(r['rating_0'] or 0), float(r['rating_1'] or 0)]
        bk = [float(r['bank_0'] or 0), float(r['bank_1'] or 0)]
    except ValueError: continue
    if min(bk) <= 10000: continue     # 坠机局
    for s in (0, 1):
        tm = r['team_%d' % s]
        if tm in seen_team: continue
        for lo, hi, bn in BANDS:
            if lo <= rt[s] < hi and len(picked[bn]) < PER_BAND:
                picked[bn].append((int(r['episode_id']), s, rt[s], bk[s], tm, r['create_time'][:10]))
                seen_team.add(tm)
                break
want = {e for b in picked.values() for e, *_ in b}
print('目标局:', len(want), {b: len(v) for b, v in picked.items()})

pf_path = RAW + '/replays_2026-08.parquet'
pf = pq.ParquetFile(pf_path)
all_ids = pq.read_table(pf_path, columns=['episode_id'])['episode_id'].to_pylist()
rpg = max(1, len(all_ids) // pf.num_row_groups)
hit_groups = sorted({i // rpg for i, e in enumerate(all_ids) if e in want})
got = {}
for gi in hit_groups:
    blob = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
    for i in range(blob.num_rows):
        eid = blob['episode_id'][i].as_py()
        if eid in want and eid not in got:
            try:
                rep = json.loads(blob['replay_json'][i].as_py())
                assert len(rep.get('steps', [])) == 720
                got[eid] = rep
            except Exception: pass
    del blob
print('提到回放:', len(got))

tpl = open(DEV + '/vIM.py').read()
m = re.search(r'base64.b64decode\(\n\"([^\"]+)\"', tpl)
manifest = []
for bn, lst in picked.items():
    for eid, s, rt, bk, tm, dt in lst:
        if eid not in got: continue
        tape = []
        for st in got[eid]['steps'][1:]:   # 跳过 steps[0]: 回放里 action 是【产生】该观测的动作(0910 逐字节验证 40/40)
            a = st[s].get('action')
            if not isinstance(a, dict):
                tape.append([['PASS'], [], []]); continue
            tape.append([a.get('farmer') or ['PASS'], list(a.get('hands') or []), list(a.get('market') or [])])
        b64 = base64.b64encode(gzip.compress(json.dumps(tape, separators=(',', ':')).encode(), 9)).decode()
        name = 'opp_%s_r%d_%s' % (bn, int(rt), str(eid)[-4:])
        open(DEV + '/%s.py' % name, 'w').write(tpl.replace(m.group(1), b64))
        manifest.append([name, bn, '%.0f' % rt, '%.0f' % bk, tm, dt])
        print('built', name, 'bank%.0f' % bk, dt)
with open(POOL + '/opp_manifest.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['name', 'band', 'rating', 'bank', 'team', 'date']); w.writerows(manifest)
print('对手池完成:', len(manifest))
