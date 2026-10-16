# 汇总 planner_proto*.json 为一张表(0905): 每个配置一行, 便于八臂对照。只读 JSON, 零算力。
import glob, json, os, re, statistics
rows = []
for f in sorted(glob.glob('/mnt/d/kaggle/data/search/planner_proto_v*.json'), key=os.path.getmtime):
    try: d = json.load(open(f))
    except Exception: continue
    name = os.path.basename(f).replace('planner_proto_', '').replace('.json', '')
    dd = []; dm = []; do = []; alt = 0; tot = 0
    for g in d:
        bm, bo = g['base']; pm, po = g['planned']
        dd.append((pm - po) - (bm - bo)); dm.append(pm - bm); do.append(po - bo)
        alt += sum(1 for e in g['log'] if e[2] in ('alt', 'W')); tot += len(g['log'])
    rows.append((name, len(d), statistics.mean(dd), min(dd), max(dd), statistics.mean(dm), statistics.mean(do), 100.0 * alt / max(1, tot), sum(1 for x in dd if x > 0)))
print('%-44s %3s %9s %9s %9s | %9s %9s | %6s %4s' % ('配置(候选_对手_e间隔_h视野_目标_s两段_活体对手_t城偏移)', '城', '均Δ钱差', '最小', '最大', 'Δ我方钱', 'Δ对手钱', '非plain', '正城'))
for r in rows:
    print('%-44s %3d %+9.0f %+9.0f %+9.0f | %+9.0f %+9.0f | %5.0f%% %2d/%d' % (r[0][:44], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[1]))
print('(Δ对手钱为负 = 我方计划压低了活体对手的收入)')
