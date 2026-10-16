# -*- coding: utf-8 -*-
# 全量收带:本地日包里【双方对局时分数都 >= THRESH】的每一局, 两个席位各抽一条 719 步录带 + 逐日开店序列 + 逐日现金,
# 落地 /mnt/d/kaggle/data/analysis/tapes_all/{ep}_s{seat}.json。USER 0909:「有那么多数据, 筛选顶尖的用全」。
import os, sys, json, csv, glob, time, collections
DAILY = '/mnt/d/kaggle/data/daily'
OUT = '/mnt/d/kaggle/data/analysis/tapes_all'
THRESH = float(os.environ.get('THRESH', '2700'))


def _one(args):
    ep, day, minsc, avgsc = args
    fp = os.path.join(DAILY, '%d.json' % ep)
    outs = [os.path.join(OUT, '%d_s%d.json' % (ep, s)) for s in (0, 1)]
    if all(os.path.exists(o) for o in outs):
        return ('skip', ep)
    try:
        d = json.load(open(fp))
    except Exception as e:
        return ('err', ep, str(e)[:60])
    st = d.get('steps') or []
    if len(st) < 720:
        return ('short', ep, len(st))
    info = d.get('info') or {}
    seed = info.get('seed') or (d.get('configuration') or {}).get('seed')
    names = info.get('TeamNames') or [None, None]
    rew = d.get('rewards') or [None, None]
    # 开店序列:每天 h0 的观测(steps[t][0]['observation'] 双方相同)
    shops = []
    for t in range(0, 720, 24):
        try:
            sh = st[t][0]['observation']['town']['unlocked_shops']
        except Exception:
            sh = None
        if sh is not None:
            for s in sh[len(shops):]:
                shops.append((t // 24, s))
    money = [[], []]
    for t in range(0, 720, 24):
        try:
            for s in (0, 1):
                money[s].append(st[t][0]['observation']['farms'][s]['money'])
        except Exception:
            pass
    made = 0
    for seat in (0, 1):
        tape = []
        ok = True
        for i in range(719):
            try:
                a = st[i + 1][seat].get('action')
            except Exception:
                ok = False; break
            if not isinstance(a, dict):
                ok = False; break
            tape.append({'farmer': a.get('farmer') or ['PASS'], 'hands': list(a.get('hands') or []), 'market': list(a.get('market') or [])})
        if not ok:
            continue
        bank = rew[seat] if isinstance(rew, list) and len(rew) > seat else None
        obank = rew[1 - seat] if isinstance(rew, list) and len(rew) > 1 - seat else None
        json.dump({'ep': str(ep), 'seed': seed, 'name': names[seat] if isinstance(names, list) and len(names) > seat else None, 'seat': seat,
                   'bank': bank, 'opp_bank': obank, 'won': (1 if (bank or 0) > (obank or 0) else 0), 'min_score': minsc, 'avg_score': avgsc,
                   'day': day, 'shops': shops, 'money': money[seat], 'tape': tape}, open(outs[seat], 'w'))
        made += 1
    return ('ok', ep, made)


if __name__ == '__main__':
    from multiprocessing import Pool
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for f in sorted(glob.glob(os.path.join(DAILY, 'manifests', 'm_*.csv'))):
        day = os.path.basename(f)[2:12]
        for r in csv.DictReader(open(f)):
            ms = float(r['min_score'] or 0)
            if ms >= THRESH and os.path.exists(os.path.join(DAILY, '%s.json' % r['episode_id'])):
                rows.append((int(r['episode_id']), day, ms, float(r['avg_score'] or 0)))
    rows = sorted(set(rows))
    print('阈值 min_score >= %.0f:%d 局待收' % (THRESH, len(rows)), flush=True)
    t0 = time.time()
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=20)
    c = collections.Counter()
    for k, r in enumerate(P.imap_unordered(_one, rows, chunksize=2)):
        c[r[0]] += 1
        if k % 50 == 0:
            print('  %d/%d  %s  [%.0fs]' % (k, len(rows), dict(c), time.time() - t0), flush=True)
    P.close(); P.join()
    print('完成 %s  [%.0fs]  落地 %s(%d 个文件)' % (dict(c), time.time() - t0, OUT, len(glob.glob(OUT + '/*.json'))))
