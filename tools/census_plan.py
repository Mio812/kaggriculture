# 经济计划普查 = 数据清洗 + 整理(USER 0902:「数据的清洗和整理你也没做吧」「把数据清洗和整理作为每日的步骤」)
# 输入: ep0901/episodes.csv(局/席/分/钱) + episode_features.csv(引擎版本) + stream_hashes.csv(h100 开局家族) + replays_2026-08.parquet(全回放)
#       + 每日新回放: /mnt/d/kaggle/data/gold_pool/replays/*.json(带 gold_manifest.csv 的 rating/bank)与 /mnt/d/kaggle/data/live_gold/*.json
# 清洗闸(DATA.md 五风险): 引擎 1.32.7(现行规则) / 席位评分 >= RMIN / 对手 bank >= 30k(排喂分局) / 本席 bank <= 200k / COMPLETED
# 归族: 数据集席位用 stream_h100; 新回放自算 our_h100(首 100 步该席动作 JSON 的 sha1 前 16 位), 对照表 census/h100_map.csv 把 our_h100 映到 stream_h100 家族
# 输出: census/census_daily.csv(逐席逐日) + census_seats.csv + census_summary.md(各家族逐日中位计划) + 每日快照 census_YYYYMMDD.md + 漂移三行
# 用法: python census_plan.py [RMIN=2400] [NFAM=6] [NPER=200] [--daily]
import os, sys, json, time, glob, hashlib
import multiprocessing as mp
import pandas as pd, pyarrow.parquet as pq

EP = '/home/mio/kaggriculture/ep0901'
PQ = EP + '/replays_2026-08.parquet'
OUT = '/mnt/d/kaggle/data/census'
GOLD = '/mnt/d/kaggle/data/gold_pool'
LIVE = '/mnt/d/kaggle/data/live_gold'
os.makedirs(OUT, exist_ok=True)
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
RMIN = int(ARGS[0]) if len(ARGS) > 0 else 2400
NFAM = int(ARGS[1]) if len(ARGS) > 1 else 6
NPER = int(ARGS[2]) if len(ARGS) > 2 else 200
DAILY = '--daily' in sys.argv
OPS = ('WATER', 'PLANT', 'HARVEST', 'FEED', 'CARE', 'FERTILIZE', 'COLLECT_FERTILIZER', 'DROP', 'PICKUP',
       'BUILD_PASTURE', 'BUILD_COOP', 'DIG', 'PLACE', 'PASS')
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
SELL_ITEMS = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'FERTILIZER', 'WHEAT', 'CARROT', 'TOMATO')
CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'CARROT', 'TOMATO')
ANIMALS = ('COW', 'SHEEP', 'GOOSE')


def our_h100(steps, seat):
    acts = []
    for si in range(min(100, len(steps))):
        st = steps[si][seat] if isinstance(steps[si][seat], dict) else {}
        acts.append(st.get('action'))
    return hashlib.sha1(json.dumps(acts, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def select_seats():
    ep = pd.read_csv(EP + '/episodes.csv')
    ep = ep[ep['state'] == 'COMPLETED']
    rows = []
    for s in (0, 1):
        o = 1 - s
        rows.append(pd.DataFrame({
            'episode_id': ep['episode_id'], 'seat': s, 'end_time': ep['end_time'],
            'sub': ep['sub_%d' % s], 'team': ep['team_%d' % s], 'bank': ep['bank_%d' % s], 'rating': ep['rating_%d' % s],
            'opp_bank': ep['bank_%d' % o], 'opp_rating': ep['rating_%d' % o], 'opp_sub': ep['sub_%d' % o]}))
    seats = pd.concat(rows, ignore_index=True)
    ef = pd.read_csv(EP + '/episode_features.csv', usecols=['episode_id', 'seat', 'engine_version'])
    sh = pd.read_csv(EP + '/stream_hashes.csv', usecols=['episode_id', 'seat', 'stream_h100'])
    seats = seats.merge(ef, on=['episode_id', 'seat'], how='inner').merge(sh, on=['episode_id', 'seat'], how='inner')
    n0 = len(seats)
    seats = seats[(seats['engine_version'] == '1.32.7') & (seats['rating'] >= RMIN)
                  & (seats['opp_bank'] >= 30000) & (seats['bank'] <= 200000)]
    n1 = len(seats)
    fam = seats['stream_h100'].value_counts()
    top = list(fam.index[:NFAM])
    seats = seats[seats['stream_h100'].isin(top)].sort_values('end_time', ascending=False)
    seats = seats.groupby('stream_h100').head(NPER).reset_index(drop=True)
    seats['family'] = seats['stream_h100'].map({h: 'F%d' % (i + 1) for i, h in enumerate(top)})
    print('数据集席位 %d -> 清洗后 %d -> 前 %d 家族抽样 %d 席; 家族规模 %s' % (n0, n1, NFAM, len(seats), fam.head(NFAM).tolist()), flush=True)
    return seats, fam.head(NFAM), top


def extract(rep, seat, meta):
    steps = rep['steps']
    out = []
    town = ((steps[-1][0].get('observation') or {}).get('town') or {}).get('unlocked_shops') or []
    h = our_h100(steps, seat)
    for d in range(30):
        row = dict(meta)
        row['day'] = d
        row['our_h100'] = h
        oc = {k: 0 for k in OPS}
        oc['MOVE'] = 0
        buy = {}
        sell = {k: 0 for k in SELL_ITEMS}
        hires = 0
        land = 0
        for hh in range(24):
            si = d * 24 + hh
            if si >= len(steps):
                break
            st = steps[si][seat] if isinstance(steps[si][seat], dict) else {}
            a = st.get('action')
            if isinstance(a, dict):
                for op in [a.get('farmer')] + list(a.get('hands') or []):
                    o = op[0] if op else 'PASS'
                    if o in MOVES:
                        oc['MOVE'] += 1
                    elif o in oc:
                        oc[o] += 1
                for m in a.get('market') or []:
                    if not m:
                        continue
                    k = m[0]
                    if k == 'HIRE':
                        hires += 1
                    elif k == 'BUY_LAND':
                        land += 1
                    elif k in ('BUY_SEED', 'BUY_ANIMAL', 'BUY_PRODUCT') and len(m) > 2:
                        key = k[4:].lower() + '_' + str(m[1]).lower()
                        buy[key] = buy.get(key, 0) + int(m[2])
                    elif k == 'SELL' and len(m) > 2 and m[1] in sell:
                        sell[m[1]] += int(m[2])
        si = min(len(steps) - 1, d * 24 + 23)
        ob = steps[si][0].get('observation') or {}
        farms = ob.get('farms') or [None, None]
        f = farms[seat] or {}
        cnt = {c: 0 for c in CROPS}
        cnt.update({a: 0 for a in ANIMALS})
        cnt.update({'PASTURE_EMPTY': 0, 'COOP_EMPTY': 0, 'WEED': 0})
        for rw in f.get('tiles') or []:
            for t in rw:
                if isinstance(t, dict):
                    if t.get('kind') == 'PLANT':
                        c = t.get('crop', 'WHEAT')
                        cnt[c] = cnt.get(c, 0) + 1
                    elif t.get('animal'):
                        cnt[t['animal']] = cnt.get(t['animal'], 0) + 1
                    elif t.get('kind') == 'PASTURE':
                        cnt['PASTURE_EMPTY'] += 1
                    elif t.get('kind') == 'COOP':
                        cnt['COOP_EMPTY'] += 1
                    elif t.get('kind') == 'WEED':
                        cnt['WEED'] += 1
        row['money'] = f.get('money')
        row['quadrants'] = len(f.get('unlocked_quadrants') or [])
        row['hires'] = hires
        row['land'] = land
        sim = min(len(steps) - 1, d * 24 + 12)
        fm = ((steps[sim][0].get('observation') or {}).get('farms') or [None, None])[seat] or {}
        row['hands_h12'] = len(fm.get('hands') or [])
        pv = ((steps[si][seat] if isinstance(steps[si][seat], dict) else {}).get('observation') or {}).get('private') or {}
        shed = pv.get('shed') or {}
        row['shed_total'] = sum(shed.values()) if shed else 0
        for k, v in cnt.items():
            row['n_' + k.lower()] = v
        for k, v in oc.items():
            row['op_' + k.lower()] = v
        for k, v in sell.items():
            row['sell_' + k.lower()] = v
        for k, v in buy.items():
            row['buy_' + k] = v
        row['shops'] = '|'.join(town)
        out.append(row)
    return out


def worker(args):
    rgs, want = args
    pf = pq.ParquetFile(PQ)
    rows = []
    for rg in rgs:
        tb = pf.read_row_group(rg)
        for eid, js in zip(tb.column('episode_id').to_pylist(), tb.column('replay_json').to_pylist()):
            if eid not in want:
                continue
            try:
                rep = json.loads(js)
            except Exception:
                continue
            for seat, meta in want[eid]:
                meta = dict(meta)
                meta['seed'] = (rep.get('info') or {}).get('seed')
                try:
                    rows += extract(rep, seat, meta)
                except Exception as e:
                    rows.append(dict(meta, day=-1, err=str(e)[:60]))
    return rows


def json_worker(args):
    paths, metas = args   # metas: {episode_id: [(seat, meta)]}
    rows = []
    for p in paths:
        try:
            rep = json.load(open(p))
        except Exception:
            continue
        stem = os.path.basename(p).split('.')[0]   # 回放 JSON 的 id 字段是 UUID, 局号取文件名/EpisodeId
        eid = int(stem) if stem.isdigit() else int((rep.get('info') or {}).get('EpisodeId') or -1)
        if eid not in metas:
            continue
        for seat, meta in metas[eid]:
            meta = dict(meta)
            meta['seed'] = (rep.get('info') or {}).get('seed')
            try:
                rows += extract(rep, seat, meta)
            except Exception as e:
                rows.append(dict(meta, day=-1, err=str(e)[:60]))
    return rows


def daily_new_seats(known_ids):
    # 金池回放(带 manifest) + 实时金区回放(rewards 里读 bank; rating 未知记 -1)
    metas = {}
    paths = []
    man = GOLD + '/gold_manifest.csv'
    if os.path.exists(man):
        mf = pd.read_csv(man)
        for p in glob.glob(GOLD + '/replays/*.json'):
            stem = os.path.basename(p).split('.')[0]
            if not stem.isdigit():
                continue
            eid = int(stem)
            if eid in known_ids:
                continue
            sub = mf[mf['episode_id'] == eid]
            if not len(sub):
                continue
            for _, r in sub.iterrows():
                other = sub[sub['seat'] != r['seat']]
                ob = float(other['bank'].iloc[0]) if len(other) else 0.0
                if r['rating'] >= RMIN and ob >= 30000 and r['bank'] <= 200000:
                    metas.setdefault(eid, []).append((int(r['seat']), {
                        'episode_id': eid, 'seat': int(r['seat']), 'family': 'NEW', 'h100': '', 'rating': float(r['rating']), 'bank': float(r['bank']),
                        'opp_rating': float(other['rating'].iloc[0]) if len(other) else -1.0, 'opp_bank': ob, 'sub': -1, 'team': int(r['team']), 'end_time': str(r['date'])}))
            if eid in metas:
                paths.append(p)
    for p in glob.glob(LIVE + '/*.json'):
        stem = os.path.basename(p).split('.')[0]
        if not stem.isdigit():
            continue   # 目录里还有 built.json 之类的清单文件
        eid = int(stem)
        if eid in known_ids or eid in metas:
            continue
        try:
            rep = json.load(open(p))
        except Exception:
            continue
        rw = rep.get('rewards') or [0, 0]
        for seat in (0, 1):
            me, op = float(rw[seat] or 0), float(rw[1 - seat] or 0)
            if op >= 30000 and 0 < me <= 200000:
                metas.setdefault(eid, []).append((seat, {'episode_id': eid, 'seat': seat, 'family': 'NEW', 'h100': '', 'rating': -1.0, 'bank': me,
                                                        'opp_rating': -1.0, 'opp_bank': op, 'sub': -1, 'team': -1, 'end_time': time.strftime('%Y-%m-%d')}))
        if eid in metas:
            paths.append(p)
    return paths, metas


def summarize(dd, famsizes, tag):
    lines = ['# 经济计划普查(引擎 1.32.7, 席位评分 >=%d, 对手 bank >=30k, 前 %d 家族各 <=%d 席) %s' % (RMIN, NFAM, NPER, time.strftime('%Y-%m-%d %H:%M'))]
    if famsizes is not None:
        lines.append('家族规模(数据集清洗后全体): ' + ', '.join('F%d=%d' % (i + 1, n) for i, n in enumerate(famsizes.tolist())))
    cols = ['money', 'n_strawberry', 'n_melon', 'n_wheat', 'n_cow', 'n_sheep', 'n_goose', 'hands_h12', 'quadrants',
            'sell_strawberry', 'sell_milk', 'sell_wool', 'sell_egg', 'sell_melon', 'sell_fertilizer', 'sell_wheat']
    for fam, g in dd.groupby('family'):
        ns = g.groupby(['episode_id', 'seat']).ngroups
        lines.append('\n## %s  (%d 席, bank 中位 %.0f, 评分中位 %.0f)' % (fam, ns, g['bank'].median(), g['rating'].median()))
        d0 = g[g['day'] == 0]
        buys = {c: d0[c].median() for c in d0.columns if c.startswith('buy_') and d0[c].median() > 0}
        lines.append('- d0 买(中位): %s ; 雇工 %.0f' % (', '.join('%s %.0f' % (k[4:], v) for k, v in sorted(buys.items())), d0['hires'].median()))
        lines.append('| day | ' + ' | '.join(c.replace('n_', '').replace('sell_', 's_')[:8] for c in cols) + ' |')
        lines.append('|' + '---|' * (len(cols) + 1))
        med = g.groupby('day')[cols].median()
        for d in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29):
            if d in med.index:
                lines.append('| %d | ' % d + ' | '.join('%.0f' % med.loc[d, c] for c in cols) + ' |')
        lands = g[g['land'] > 0].groupby(['episode_id', 'seat'])['day'].min()
        lines.append('- 首次买地日中位 %.0f' % (lands.median() if len(lands) else -1))
    return lines


def main():
    t0 = time.time()
    seats, famsizes, top = select_seats()
    seats.to_csv(OUT + '/census_seats.csv', index=False)
    want = {}
    for _, r in seats.iterrows():
        meta = {'episode_id': int(r.episode_id), 'seat': int(r.seat), 'family': r.family, 'h100': r.stream_h100,
                'rating': float(r.rating), 'bank': float(r.bank), 'opp_rating': float(r.opp_rating), 'opp_bank': float(r.opp_bank),
                'sub': int(r['sub']), 'team': int(r.team), 'end_time': r.end_time}
        want.setdefault(int(r.episode_id), []).append((int(r.seat), meta))
    nproc = mp.cpu_count()
    daily_csv = OUT + '/census_daily.csv'
    if DAILY and os.path.exists(daily_csv):
        df = pd.read_csv(daily_csv)
        print('每日模式: 复用数据集部分 %d 行' % len(df), flush=True)
    else:
        pf = pq.ParquetFile(PQ)
        md = pf.metadata
        rgs = []
        for i in range(md.num_row_groups):
            st = md.row_group(i).column(0).statistics
            if st is None:
                rgs.append(i)
                continue
            if any(st.min <= e <= st.max for e in want):
                rgs.append(i)
        print('需要读的 row group %d / %d (按元数据 min/max 定位)' % (len(rgs), md.num_row_groups), flush=True)
        chunks = [rgs[i::nproc] for i in range(nproc)]
        with mp.Pool(nproc) as pool:
            res = pool.map(worker, [(c, want) for c in chunks])
        df = pd.DataFrame([r for rr in res for r in rr]).fillna(0)
    # 每日新回放
    if DAILY:
        known = set(df['episode_id'].astype(int).tolist())
        paths, metas = daily_new_seats(known)
        if paths:
            chunks = [paths[i::nproc] for i in range(nproc)]
            with mp.Pool(nproc) as pool:
                res = pool.map(json_worker, [(c, metas) for c in chunks])
            new = pd.DataFrame([r for rr in res for r in rr]).fillna(0)
            # 归族: our_h100 -> stream_h100 对照(用数据集席位建表)
            base = df[(df['day'] == 0) & (df['our_h100'] != 0)][['our_h100', 'h100', 'family']].drop_duplicates() if 'our_h100' in df.columns else pd.DataFrame()
            if len(base) and len(new):
                mp_ = base.drop_duplicates('our_h100').set_index('our_h100')['family'].to_dict()
                new['family'] = new['our_h100'].map(mp_).fillna('NEW')
                base.to_csv(OUT + '/h100_map.csv', index=False)
            df = pd.concat([df, new], ignore_index=True).fillna(0)
            print('每日新回放并入 %d 席(%d 局); 归族后 NEW 家族席位 %d' % (len(metas), len(paths), int((new['family'] == 'NEW').sum()) if len(new) else 0), flush=True)
        else:
            print('每日新回放: 无新增(全部已在表中或未过闸)', flush=True)
    df.to_csv(daily_csv, index=False)
    dd = df[df['day'] >= 0]
    got = dd.groupby(['episode_id', 'seat']).ngroups
    print('逐日表 %d 行, %d 席, %.0fs' % (len(df), got, time.time() - t0), flush=True)
    lines = summarize(dd, famsizes, 'all')
    open(OUT + '/census_summary.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    if DAILY:
        snap = OUT + '/census_%s.md' % time.strftime('%Y%m%d')
        # 漂移三行: 家族占比 / F1 d0 买单与 d10 现金 / 新家族
        fam_share = dd[dd['day'] == 0]['family'].value_counts(normalize=True)
        f1 = dd[dd['family'] == 'F1']
        drift = ['## 漂移(每日)', '- 家族席位占比: ' + ', '.join('%s %.0f%%' % (k, 100 * v) for k, v in fam_share.items()),
                 '- F1 d0 买单中位: ' + ', '.join('%s %.0f' % (c[4:], f1[f1['day'] == 0][c].median()) for c in f1.columns if c.startswith('buy_') and f1[f1['day'] == 0][c].median() > 0)
                 + '; d10 现金中位 %.0f' % (f1[f1['day'] == 10]['money'].median() if len(f1) else 0),
                 '- NEW(未归族)席位: %d' % int((dd[dd['day'] == 0]['family'] == 'NEW').sum())]
        open(snap, 'w', encoding='utf-8').write('\n'.join(lines + [''] + drift) + '\n')
        print('\n'.join(drift))
        print('-> %s' % snap)
    print('\n'.join(lines[:4]))
    print('-> %s/census_summary.md' % OUT)


if __name__ == '__main__':
    main()
