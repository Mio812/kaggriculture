# 每日金区数据管线: 拉取 -> 筛选 -> 清理 -> 金池入库(USER 0903:「做好每日数据的筛选和清理」)
# 清理规则(全部来自实测教训, 勿删):
#  R1 日期闸: >= 2026-08-28(平衡补丁后; 8/7-8/8 的 rating3000+ 全是旧规则毒数据)
#  R2 竞技闸: 双方 rating >= 1600(kwa陷阱: 喂分局 bank 虚高, solo $30k)
#  R3 精英席: 席位 rating >= 2000 才标记为磁带候选(金牌区+银牌上半区)
#  R4 坠机闸: 双方 bank > 10000(agent 报错/摆烂局污染模仿源)
#  R5 完整性: 回放可解析且 720 步
# 输出: /mnt/d/kaggle/data/gold_pool/{replays/*.json, gold_manifest.csv, runlog.txt}
import os, sys, json, csv, subprocess, datetime

POOL = '/mnt/d/kaggle/data/gold_pool'
RAW = '/home/mio/kaggriculture/ep0901'
PATCH_DATE = '2026-08-28'
os.makedirs(POOL + '/replays', exist_ok=True)

def log(msg):
    line = '[%s] %s' % (datetime.datetime.now().strftime('%m-%d %H:%M'), msg)
    print(line, flush=True)
    open(POOL + '/runlog.txt', 'a').write(line + '\n')

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True)

# ---- 1. 刷新索引 ----
os.environ.setdefault('KAGGLE_API_TOKEN', open(os.path.expanduser('~/.kaggle/access_token')).read().strip())
r = sh('cd %s && /home/mio/lz/bin/python -m kaggle datasets download georgymamarin/kaggriculture-episodes -f episodes.csv -p . --force 2>&1' % RAW)
log('索引刷新: %s' % ('OK' if os.path.exists(RAW + '/episodes.csv') else 'FAIL ' + r.stdout[-200:]))

# ---- 2. 筛选 ----
rows = list(csv.DictReader(open(RAW + '/episodes.csv')))
seen = set()
if os.path.exists(POOL + '/gold_manifest.csv'):
    seen = {r2['episode_id'] for r2 in csv.DictReader(open(POOL + '/gold_manifest.csv'))}
cand = []
drop = {'date': 0, 'compete': 0, 'crash': 0, 'dup': 0}
for r2 in rows:
    eid = r2['episode_id']
    if eid in seen: drop['dup'] += 1; continue
    if r2['create_time'] < PATCH_DATE: drop['date'] += 1; continue
    try:
        rt = [float(r2['rating_0'] or 0), float(r2['rating_1'] or 0)]
        bk = [float(r2['bank_0'] or 0), float(r2['bank_1'] or 0)]
    except ValueError:
        drop['crash'] += 1; continue
    if min(rt) < 1600: drop['compete'] += 1; continue
    if min(bk) <= 10000: drop['crash'] += 1; continue
    if max(rt) < 2000: drop['compete'] += 1; continue
    cand.append((eid, r2['create_time'][:10], rt, bk, [r2['team_0'], r2['team_1']]))
log('筛选: 总%d 新候选%d | 剔除 旧规则%d 非竞技%d 坠机%d 已入库%d' % (
    len(rows), len(cand), drop['date'], drop['compete'], drop['crash'], drop['dup']))

# ---- 3. 提取可用回放(parquet 水位内) + R5 完整性 ----
import pyarrow.parquet as pq
pf_path = RAW + '/replays_2026-08.parquet'
extracted, r5_fail, pending = 0, 0, 0
wm = 0
try:
    if os.path.exists(pf_path):
        pf = pq.ParquetFile(pf_path)
        all_ids = pq.read_table(pf_path, columns=['episode_id'])['episode_id'].to_pylist()
        wm = max(all_ids)
        want = {int(e) for e, *_ in cand if int(e) <= wm}
        rows_per_group = max(1, len(all_ids) // pf.num_row_groups)
        hit_groups = sorted({i // rows_per_group for i, e in enumerate(all_ids) if e in want})
        log('提取预备: 水位%d 目标%d 命中行组%d' % (wm, len(want), len(hit_groups)))
        for gi in hit_groups:
            blob = pf.read_row_group(gi, columns=['episode_id', 'replay_json'])
            for i in range(blob.num_rows):
                eid = blob['episode_id'][i].as_py()
                if eid not in want: continue
                try:
                    rep = json.loads(blob['replay_json'][i].as_py())
                    assert len(rep.get('steps', [])) == 720
                    json.dump(rep, open(POOL + '/replays/%d.json' % eid, 'w'))
                    extracted += 1
                except Exception:
                    r5_fail += 1
            del blob
except Exception as e:
    log('提取步异常(大声版): %r' % e)
pending = len(cand) - extracted - r5_fail
log('提取: 水位%d 落盘%d 完整性剔除%d 待下批%d' % (wm, extracted, r5_fail, pending))

# ---- 4. 金池清单(带磁带候选标记) ----
new_file = not os.path.exists(POOL + '/gold_manifest.csv')
with open(POOL + '/gold_manifest.csv', 'a', newline='') as f:
    w = csv.writer(f)
    if new_file:
        w.writerow(['episode_id', 'date', 'seat', 'team', 'rating', 'bank', 'tape_cand', 'replay'])
    for eid, dt, rt, bk, tm in cand:
        have = os.path.exists(POOL + '/replays/%s.json' % eid)
        for s in (0, 1):
            w.writerow([eid, dt, s, tm[s], '%.0f' % rt[s], '%.0f' % bk[s],
                        1 if (rt[s] >= 2000 and bk[s] >= 100000) else 0, 1 if have else 0])
log('金池清单已更新. 顶级新候选:')
top = sorted([(rt[s], bk[s], eid, s) for eid, dt, rt, bk, tm in cand for s in (0, 1)
              if rt[s] >= 2000 and bk[s] >= 100000], reverse=True)[:5]
for rt_, bk_, eid, s in top:
    log('  rating%.0f bank%.0f ep%s seat%d %s' % (rt_, bk_, eid, s, '可用' if os.path.exists(POOL + '/replays/%s.json' % eid) else '待回放'))
log('DONE')
