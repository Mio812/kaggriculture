# -*- coding: utf-8 -*-
"""fetch_eps.py — 为「真实天梯对手录带池」扩容拉回放。严格预算, 分两段跑。

  --list          ListEpisodes 一次(仅当缓存不存在/过期), 原样落盘 -> LIST_CACHE, 再打印候选表, 不下载。
  --download N    只读缓存, 下 N 局(默认 0), 每局间隔 >= 2.0 s, 浏览器 UA, 落盘到 /mnt/d/kaggle/data/live_gold/。

预算硬闸: ListEpisodes 每次运行最多 1 次; 下载数 = min(N, MAXDL_HARD)。429 立刻停手。
"""
import argparse
import json
import os
import sys
import time

import requests

SUB = 56011090
LIST_CACHE = '/mnt/d/kaggle/data/ladder_%d/listepisodes_raw_0906.json' % SUB
OUT_DIR = '/mnt/d/kaggle/data/live_gold'
CACHED_DIRS = ('/mnt/d/kaggle/data/live_gold', '/mnt/d/kaggle/data/ladder_%d' % SUB,
               '/mnt/d/kaggle/data/gold_pool/replays', '/home/mio/kaggriculture/ep0830', '/home/mio/kaggriculture/ep0901')
TAPE_DIR = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
MAXDL_HARD = 16
MIN_SCORE = 2300


def session():
    # ⛔ 表头必须与 tools/ladder_readout.py、tools_win/top_pull.py 逐字一致(实测能用的那一份):
    #    换成长 Chrome UA 时 ListEpisodes 返回 HTTP 200 但空 body(0906 实测踩过, 白烧一次调用)。
    tok = open(os.path.expanduser('~/.kaggle/access_token')).read().strip()
    s = requests.Session()
    s.headers.update({'User-Agent': 'Mozilla/5.0',
                      'Content-Type': 'application/json', 'Authorization': 'Bearer ' + tok})
    return s


def cached_eps():
    have = {}
    for d in CACHED_DIRS:
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.endswith('.json') and f[:1].isdigit():
                have.setdefault(f.split('.')[0], os.path.join(d, f))
    return have


def taped_eps():
    if not os.path.isdir(TAPE_DIR):
        return {}
    return {f.split('_')[0]: f for f in os.listdir(TAPE_DIR) if f.endswith('.json')}


def do_list():
    if os.path.exists(LIST_CACHE):
        print('[list] 复用今日缓存 %s (%.1f KB, mtime %s)' % (
            LIST_CACHE, os.path.getsize(LIST_CACHE) / 1024.0,
            time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(LIST_CACHE)))))
        return json.load(open(LIST_CACHE))
    s = session()
    r = s.post('https://www.kaggle.com/api/i/competitions.EpisodeService/ListEpisodes',
               json={'submissionId': SUB}, timeout=60)
    print('[list] ListEpisodes HTTP %d, ct=%r, %d bytes (API 调用 +1)' % (
        r.status_code, r.headers.get('content-type'), len(r.content)))
    raw = LIST_CACHE + '.raw'
    os.makedirs(os.path.dirname(LIST_CACHE), exist_ok=True)
    with open(raw, 'wb') as f:
        f.write(r.content)
    if r.status_code != 200 or not r.content:
        print('[list] 空 body / 非 200, 原始字节已存 %s, 前 200 字节: %r' % (raw, r.content[:200]))
        sys.exit(1)
    try:
        j = r.json()
    except Exception as e:
        print('[list] JSON 解析失败 %s; 原始字节已存 %s; 前 200 字节 %r' % (e, raw, r.content[:200]))
        sys.exit(1)
    os.makedirs(os.path.dirname(LIST_CACHE), exist_ok=True)
    json.dump(j, open(LIST_CACHE, 'w'))
    print('[list] 原样落盘 -> %s' % LIST_CACHE)
    return j


def rows_of(j):
    my_team = None
    for ep in j.get('episodes', []):
        for a in ep.get('agents', []):
            if a.get('submissionId') == SUB:
                my_team = a.get('teamId')
    rows = []
    for ep in j.get('episodes', []):
        ags = ep.get('agents', [])
        me = next((a for a in ags if a.get('submissionId') == SUB), None)
        op = next((a for a in ags if a.get('submissionId') != SUB), None)
        if not me or not op:
            continue
        rows.append({'ep': str(ep['id']), 'end': ep.get('endTime', ''),
                     'my_reward': float(me.get('reward') or 0), 'my_score': float(me.get('updatedScore') or 0),
                     'my_seat': me.get('index'),
                     'opp_reward': float(op.get('reward') or 0), 'opp_score': float(op.get('updatedScore') or 0),
                     'opp_sub': op.get('submissionId'), 'opp_team': op.get('teamId'),
                     'opp_name': op.get('teamName') or op.get('name') or ''})
    rows.sort(key=lambda x: x['end'])
    return rows, my_team


def select(rows, my_team, min_score=MIN_SCORE):
    have = cached_eps()
    taped = taped_eps()
    taped_teams = set()
    for r in rows:
        if r['ep'] in taped:
            taped_teams.add(r['opp_team'])
    free, cand, skipped = [], [], []
    seen_team = set(taped_teams)
    for r in sorted(rows, key=lambda x: -x['opp_score']):
        if r['ep'] in taped:
            continue
        if r['opp_team'] == my_team or r['opp_sub'] == SUB:
            skipped.append((r, 'OUR_OWN'))
            continue
        if r['opp_score'] < min_score:
            skipped.append((r, 'LOW_%.0f' % r['opp_score']))
            continue
        if r['ep'] in have:
            free.append(r)
            seen_team.add(r['opp_team'])
            continue
        cand.append(r)
    # 去重: 每个 team 只留评分最高的一局, 且不与已有带/免费带的 team 重复
    picked, dup = [], []
    for r in cand:
        if r['opp_team'] in seen_team:
            dup.append(r)
            continue
        seen_team.add(r['opp_team'])
        picked.append(r)
    return free, picked, dup, taped, taped_teams


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--download', type=int, default=0)
    ap.add_argument('--min-score', type=float, default=MIN_SCORE)
    args = ap.parse_args()

    j = do_list()
    rows, my_team = rows_of(j)
    print('[list] 对局 %d 条, 我方 team=%s, 最后一局 %s' % (len(rows), my_team, rows[-1]['end'][:16] if rows else '-'))
    free, picked, dup, taped, taped_teams = select(rows, my_team, args.min_score)
    print('[sel] 已有带 %d 条(team %d 个); 缓存里可免费造带 %d 局; 需下载的新 team 候选 %d 局; 同 team 重复丢弃 %d 局'
          % (len(taped), len(taped_teams), len(free), len(picked), len(dup)))
    print('--- 免费(回放已在本地) ---')
    for r in free:
        print('  %s %s opp=%s team=%s score=%.0f  my %.0f vs opp %.0f  %s' % (
            r['ep'], r['end'][:16], r['opp_sub'], r['opp_team'], r['opp_score'], r['my_reward'], r['opp_reward'],
            'W' if r['my_reward'] > r['opp_reward'] else 'L'))
    print('--- 待下载(按对手评分降序, 每 team 一局) ---')
    for i, r in enumerate(picked[:30]):
        print('  %2d %s %s opp=%s team=%s score=%.0f  my %.0f vs opp %.0f  %s' % (
            i + 1, r['ep'], r['end'][:16], r['opp_sub'], r['opp_team'], r['opp_score'], r['my_reward'], r['opp_reward'],
            'W' if r['my_reward'] > r['opp_reward'] else 'L'))

    n = min(args.download, MAXDL_HARD)
    if n <= 0:
        print('[dl] --download 0, 不下载。')
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    s = session()
    dl = 0
    for r in picked:
        if dl >= n:
            break
        fp = os.path.join(OUT_DIR, '%s.json' % r['ep'])
        if os.path.exists(fp):
            continue
        t0 = time.time()
        rr = s.get('https://www.kaggleusercontent.com/episodes/%s.json' % r['ep'], timeout=180)
        if rr.status_code == 429:
            print('[dl] 429 限速 — 停手, 已下 %d' % dl)
            break
        if rr.status_code != 200 or len(rr.content) < 100000:
            print('[dl] FAIL ep %s HTTP %d len %d' % (r['ep'], rr.status_code, len(rr.content)))
            time.sleep(2.2)
            continue
        with open(fp, 'wb') as f:
            f.write(rr.content)
        dl += 1
        print('[dl] %2d/%d ep %s  %.1f MB  %.1f s  (team %s score %.0f)' % (
            dl, n, r['ep'], len(rr.content) / 1e6, time.time() - t0, r['opp_team'], r['opp_score']))
        sys.stdout.flush()
        time.sleep(2.2)
    print('[dl] 本次下载 %d 局 -> %s' % (dl, OUT_DIR))


if __name__ == '__main__':
    main()
