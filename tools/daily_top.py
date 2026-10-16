# -*- coding: utf-8 -*-
# 每日顶端数据链 —— USER 0910/0911 硬规矩:「每日的顶端数据下载筛选更新每天都要做」
#   ①「像 ptcg 一样每次更新之后只用当天和前五天建池子,筛选出真正的高分而不是低分」
#   ②「应该去定前一百名的数据,其他的比例降低或者不用」
#
# 每天做四件事(⛔ 严禁提交, 定时任务内不许 kaggle competitions submit):
#   1. 刷天梯榜面快照(1 次轻量调用)-> leaderboard_<date>.json, 带官方快照时刻
#   2. 拉官方每日精英包 kaggle/kaggriculture-episodes-YYYY-MM-DD(当天可能还没发布 -> 403, 正常)
#      ⭐ 日包不是全量, 是【当天评分最高的一批对局】: 09-07 那包 663 局,
#         两人中较弱者的对局时 rating 最低 2726 / 中位 2813。
#   3. 只留最近 WIN_DAYS 天的包(滚动窗口), 更旧的删掉(每天约 20 GB)
#   4. 用窗口内的包重建精英对手池, 报窗口/局数/对手数/分位/新增
#
# ⛔ 抽带一律 steps[t+1](0910 逐字节验证 40/40, RUNS 0910j);录带只放原生席位。
import os, sys, json, csv, glob, shutil, subprocess, datetime, collections

DAILY = '/mnt/d/kaggle/data/daily'
IDX = '/mnt/d/kaggle/data/index'
KG = '/home/mio/lz/bin/python -m kaggle'
WIN_DAYS = int(os.environ.get("WIN_DAYS", "6"))   # 0924: 可由环境覆盖(USER: 两天足够换人群)
LOG = []


def log(m):
    print(m, flush=True)
    LOG.append(m)


def sh(cmd, timeout=3600):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def step1_leaderboard(today):
    """榜面快照。文件名自带官方 UTC 时刻 -> 报数必须带时刻(doctrine 一·6)。"""
    import zipfile
    rc, out = sh('cd %s && %s competitions leaderboard kaggriculture --download -p .' % (IDX, KG))
    z = os.path.join(IDX, 'kaggriculture.zip')
    if not os.path.exists(z):
        log('  ⚠️ 榜面拉取失败,沿用旧快照:%s' % out.strip().splitlines()[-1:])
        return None
    zf = zipfile.ZipFile(z); nm = zf.namelist()[0]
    snap = nm.split('-', 2)[2].replace('.csv', '')
    import io as _io
    rows = list(csv.DictReader(_io.TextIOWrapper(zf.open(nm), encoding='utf-8-sig')))
    rows.sort(key=lambda r: -float(r['Score']))
    teams = [{'rank': i + 1, 'team_id': int(r['TeamId']), 'team': r['TeamName'],
              'score': float(r['Score'])} for i, r in enumerate(rows)]
    for p in (IDX + '/leaderboard_%s.json' % today, IDX + '/leaderboard_latest.json'):
        json.dump({'snapshot': snap, 'teams': teams}, open(p, 'w'), ensure_ascii=False)
    log('  榜面快照 %s UTC:%d 支队;#1 %s %.1f · #100 %.1f · #300 %.1f'
        % (snap, len(teams), teams[0]['team'], teams[0]['score'],
           teams[99]['score'] if len(teams) > 99 else -1,
           teams[299]['score'] if len(teams) > 299 else -1))
    return snap


def step2_packs(today):
    """拉最近几天的官方日包。已在盘的跳过;当天未发布会 403(正常, 不算失败)。"""
    d0 = datetime.date.fromisoformat(today)
    got, missing = [], []
    for k in range(WIN_DAYS):
        day = (d0 - datetime.timedelta(days=k)).isoformat()
        mf = DAILY + '/manifests/m_%s.csv' % day
        if os.path.exists(mf):
            got.append(day)
            continue
        rc, out = sh('cd %s && %s datasets download kaggle/kaggriculture-episodes-%s -p . --unzip'
                     % (DAILY, KG, day), timeout=5400)
        if os.path.exists(DAILY + '/manifest.csv'):
            os.makedirs(DAILY + '/manifests', exist_ok=True)
            shutil.move(DAILY + '/manifest.csv', mf)
            got.append(day)
            log('  ✅ 拉到 %s 的日包' % day)
        else:
            missing.append(day)
            if '403' in out:
                log('  · %s 的日包尚未发布(403)' % day)
            else:
                log('  ⚠️ %s 拉取失败: %s' % (day, out.strip().splitlines()[-1:]))
    return sorted(got), missing


def step3_prune(today):
    """只留最近 WIN_DAYS 天。日包每天约 20 GB, 不剪会堆满。"""
    d0 = datetime.date.fromisoformat(today)
    keep = set((d0 - datetime.timedelta(days=k)).isoformat() for k in range(WIN_DAYS))
    eps = set()
    for f in sorted(glob.glob(DAILY + '/manifests/m_*.csv')):
        day = os.path.basename(f)[2:12]
        ids = [r['episode_id'] for r in csv.DictReader(open(f, encoding='utf-8'))]
        if day in keep:
            eps.update(ids)
        else:
            n = 0
            for e in ids:
                p = DAILY + '/%s.json' % e
                if os.path.exists(p):
                    os.remove(p); n += 1
            os.remove(f)
            log('  🗑 剪掉窗口外的 %s:%d 局' % (day, n))
    orphan = [p for p in glob.glob(DAILY + '/*.json')
              if os.path.basename(p)[:-5] not in eps]
    for p in orphan:
        os.remove(p)
    if orphan:
        log('  🗑 清掉 %d 个孤儿回放' % len(orphan))
    return eps


def step4_pool():
    rc, out = sh('cd /mnt/d/kaggle/kaggriculture && /home/mio/lz/bin/python intent/daily_pool2.py')
    for ln in out.strip().split('\n'):
        if ln.strip():
            log('  | ' + ln)
    return rc == 0


if __name__ == '__main__':
    today = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
    t0 = datetime.datetime.now()
    log('=' * 78)
    log('每日顶端数据链  %s   (滚动窗口 %d 天)' % (today, WIN_DAYS))
    log('=' * 78)

    log('[1/4] 天梯榜面快照')
    step1_leaderboard(today)

    log('[2/4] 官方每日精英包')
    got, missing = step2_packs(today)
    log('  窗口内在盘 %d 天:%s' % (len(got), ' '.join(got)))

    log('[3/4] 剪掉窗口外的旧包')
    step3_prune(today)
    free = shutil.disk_usage('/mnt/d').free / 1e9
    sz = sum(os.path.getsize(p) for p in glob.glob(DAILY + '/*.json')) / 1e9
    log('  日包占用 %.1f GB;D 盘剩余 %.0f GB' % (sz, free))

    log('[4/4] 重建精英对手池')
    ok = step4_pool()

    log('')
    log('用时 %.0f 分钟;⛔ 本链不提交任何东西(提交决定权在 USER)' %
        ((datetime.datetime.now() - t0).total_seconds() / 60))
    open(IDX + '/daily_top_%s.log' % today, 'w', encoding='utf-8').write('\n'.join(LOG))
    sys.exit(0 if ok else 1)
