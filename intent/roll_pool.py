# -*- coding: utf-8 -*-
# 滚动窗口对手池 —— USER 0910 两条硬规矩:
#   ①「像 ptcg 一样每次更新之后只用当天和前五天建池子」→ 6 天滚动窗口, 不是全历史
#   ②「应该去定前一百名的数据, 其他的比例降低或者不用」→ 按【天梯前 100 名】选队, 尾部限额
#
# 为什么必须换掉旧池(全部量到过):
#   · 旧闸 R3 是 seat rating>=2000, 而窗口内 seat rating 的【中位数就是 1975】⇒ 那不是高分是中位数
#   · 旧池 56 个对手大半是 r5 家族(相关 0.974-0.998)⇒ r5 在 K 折上只比 vN22c 高 2.6pp, 天梯却高 1,014 分
#   · PTCG 教训: 磁带新鲜度半衰期 ~2 天(8/28 带被 8/30 带 0-16 屠), 而旧池已经旧了 10 天
#
# 五道闸(在滚动窗口内):
#   G1 日期 ∈ 最近 6 天(以索引里实际存在的最后一天为锚, 自动滚动)
#   G2 该席位的队【当前天梯排名 <= 100】(榜面快照带时刻, 报数须带时刻)
#   G3 巅峰语境: 该局【对局当时】的 rating >= PEAK_MIN —— 防止把前 100 名的爬分期虐菜局收进来
#      (PTCG doctrine 三·3: 取带看该局的 updatedScore, 不是队伍名气)
#   G4 双方 bank > 10000 且对手 rating >= 1600 —— 剔喂分局
#   G5 回放可解析且满 719 步
#
# ⛔ 与既有池/干净留出集去重, 不污染留出集。
# 尾部(101-300 名)单独落一个目录, 默认限额很小, 绝不静默稀释主池。
import os, sys, json, csv, collections, time, io

EP = '/home/mio/kaggriculture/ep0901'
IDX = '/mnt/d/kaggle/data/index'
AN = '/mnt/d/kaggle/data/analysis'
PARQ = '/mnt/d/kaggle/data/parquet/replays_2026-09.parquet'
OUT_TOP = AN + '/ladder_opp_tapes_top100'
OUT_TAIL = AN + '/ladder_opp_tapes_tail'

WIN_DAYS = 6          # 当天 + 前五天
TOP_N = 100           # G2
PEAK_MIN = 2400       # G3
PER_TEAM = 6          # 每队最多几条, 保对手多样性
TAIL_RANK = 300       # 尾部段
TAIL_RATIO = 0.20     # 尾部最多占主池的比例(USER:「其他的比例降低或者不用」)


def rg_map():
    """episode_id -> parquet 行组号。扫一次缓存下来, 之后按需只读单个行组。"""
    cache = IDX + '/parquet_09_rg.json'
    if os.path.exists(cache):
        return {int(k): v for k, v in json.load(open(cache)).items()}
    import pyarrow.parquet as pq
    f = pq.ParquetFile(PARQ)
    m = {}
    for i in range(f.metadata.num_row_groups):
        for e in f.read_row_group(i, columns=['episode_id']).column(0).to_pylist():
            m[int(e)] = i
    json.dump(m, open(cache, 'w'))
    return m


def num(x):
    try:
        return float(x)
    except Exception:
        return -1.0


def select():
    lbj = json.load(open(IDX + '/leaderboard_0908.json'))
    lb = {t['team_id']: t for t in lbj['teams']}
    rows = list(csv.DictReader(open(EP + '/episodes.csv', encoding='utf-8')))
    dates = sorted(set((r['create_time'] or '')[:10] for r in rows if r.get('create_time')))
    W = set(dates[-WIN_DAYS:])

    # 既有池的 episode: 去重 + 防留出集污染
    import glob
    used = set()
    for d in glob.glob(AN + '/ladder_opp_tapes*'):
        if d.endswith('_top100') or d.endswith('_tail'):
            continue
        for f in glob.glob(d + '/*.json'):
            used.add(os.path.basename(f).split('_')[0])

    tiers = collections.defaultdict(list)
    for r in rows:
        d = (r['create_time'] or '')[:10]
        if d not in W or r['episode_id'] in used:
            continue
        for s in (0, 1):
            try:
                tm = int(r['team_%d' % s])
            except Exception:
                continue
            e = lb.get(tm)
            if not e:
                continue
            rt = num(r['rating_%d' % s]); bk = num(r['bank_%d' % s])
            ort = num(r['rating_%d' % (1 - s)]); obk = num(r['bank_%d' % (1 - s)])
            if bk <= 10000 or obk <= 10000 or ort < 1600:      # G4
                continue
            k = e['rank']
            if k <= TOP_N:
                if rt < PEAK_MIN:                              # G3 巅峰语境
                    continue
                tiers['top'].append((int(r['episode_id']), s, tm, k, rt, bk, obk, e['team'], e['score'], d))
            elif k <= TAIL_RANK:
                tiers['tail'].append((int(r['episode_id']), s, tm, k, rt, bk, obk, e['team'], e['score'], d))
    return lbj['snapshot'], sorted(W), tiers, len(used)


def cap(cands, per_team, limit=None):
    """按排名优先 + 每队限额挑选, 排名同则取该局 rating 高的。"""
    cands = sorted(cands, key=lambda x: (x[3], -x[4]))
    per = collections.Counter(); seen = set(); out = []
    for c in cands:
        if per[c[2]] >= per_team or (c[0], c[1]) in seen:
            continue
        seen.add((c[0], c[1])); per[c[2]] += 1; out.append(c)
        if limit and len(out) >= limit:
            break
    return out


def _mk(args):
    """从 parquet 单个行组取回放, 抽出该席位的 719 步动作流。"""
    import pyarrow.parquet as pq
    ep, seat, tm, rank, rating, bank, obank, name, score, day, rg, outdir = args
    try:
        t = pq.ParquetFile(PARQ).read_row_group(rg, columns=['episode_id', 'replay_json'])
        ids = t.column(0).to_pylist()
        d = json.loads(t.column(1)[ids.index(ep)].as_py())
    except Exception:
        return None
    st = d.get('steps') or []
    if len(st) < 720:                                          # G5
        return None
    seed = ((d.get('info') or {}).get('seed')
            or (d.get('configuration') or {}).get('seed'))
    if seed is None:
        return None
    tape = []
    for i in range(719):
        try:
            a = st[i + 1][seat].get('action')   # 同上: 前移一步
        except Exception:
            return None
        if not isinstance(a, dict):
            return None
        tape.append({'farmer': a.get('farmer') or ['PASS'],
                     'hands': list(a.get('hands') or []),
                     'market': list(a.get('market') or [])})
    fn = '%d_r%03d.json' % (ep, rank)
    json.dump({'ep': str(ep), 'seed': int(seed), 'name': name, 'seat': seat,
               'rating': rating, 'bank': bank, 'opp_bank': obank,
               'won': 1 if bank > obank else 0,
               'lb_rank': rank, 'lb_score': score, 'day': day, 'tape': tape},
              open(os.path.join(outdir, fn), 'w'))
    return fn, name, rank, rating, day


if __name__ == '__main__':
    from multiprocessing import Pool
    t0 = time.time()
    snap, W, tiers, nused = select()
    print('榜面快照 %s UTC   滚动窗口 %s ~ %s(%d 天)' % (snap, W[0], W[-1], len(W)))
    print('既有池 %d 个 episode 已排除(防留出集污染)' % nused)
    for k, lab in (('top', '前 %d 名' % TOP_N), ('tail', '%d-%d 名' % (TOP_N + 1, TAIL_RANK))):
        v = tiers[k]
        print('  %-12s %6d 席位  %3d 支队' % (lab, len(v), len(set(x[2] for x in v))))

    M = rg_map()
    print('parquet 行组索引 %d 局  [%.0fs]' % (len(M), time.time() - t0), flush=True)

    top = [c for c in cap(tiers['top'], PER_TEAM) if c[0] in M]
    tail = [c for c in cap(tiers['tail'], 2, int(len(top) * TAIL_RATIO)) if c[0] in M]
    print('限额后(每队≤%d): 主池 %d 条 / 尾部 %d 条(尾部≤主池 %.0f%%)'
          % (PER_TEAM, len(top), len(tail), 100 * TAIL_RATIO), flush=True)

    P = Pool(12, maxtasksperchild=1)
    made = {}
    for tag, sel, outdir in (('主池 top100', top, OUT_TOP), ('尾部 101-300', tail, OUT_TAIL)):
        os.makedirs(outdir, exist_ok=True)
        jobs = [tuple(c) + (M[c[0]], outdir) for c in sel]
        made[tag] = [x for x in P.map(_mk, jobs) if x]
    P.close(); P.join()

    print()
    print('=' * 84)
    for tag, m in made.items():
        if not m:
            print('%s: 0 条' % tag); continue
        rt = sorted(x[3] for x in m)
        by = collections.Counter(x[4] for x in m)
        print('%s: %d 条录带 / %d 个对手 / 排名 #%d~#%d' %
              (tag, len(m), len(set(x[1] for x in m)), min(x[2] for x in m), max(x[2] for x in m)))
        print('   对局时 rating: min %.0f  中位 %.0f  max %.0f' % (rt[0], rt[len(rt) // 2], rt[-1]))
        print('   逐日: %s' % dict(sorted(by.items())))
    print('=' * 84)
    print('落地: %s  +  %s   [%.0fs]' % (OUT_TOP, OUT_TAIL, time.time() - t0))
