# -*- coding: utf-8 -*-
# 离线最优反应表(book)试点(0920):d9 神谕说 23 局负局里 19 局 top-8 里有赢家, 但那是【已知真实未来店序】的上限。
#   本试点问:只知道 d9 时已开的店(前缀), 用 F 条【采样的】未来店序对 thomas 反应式实打每个候选, 取平均差额最高的候选(book 选法), 它在【真实】未来店序下能赢多少?
#   数据: h2h_oracle 的追踪(_t216)与强制续跑(_o216_<rid>)已给真实未来下每个候选的差额;这里补采样未来下的实打(缓存 _o216f<k>_<rid>.json)。
#   用法: PKG=<包> OPP=<对手> DIR=analysis/h2h_h12_thomas2945 STEP=216 F=3 TOPN=5 LIMIT=24 NPROC=8 python intent/book_pilot.py
import os, sys, json, glob, random, multiprocessing as mp, time
os.environ.setdefault('BASE', ''); os.environ.setdefault('MODE', 'trace')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import h2h_oracle as H
DIR = os.environ['DIR']; STEP = int(os.environ.get('STEP', '216')); F = int(os.environ.get('F', '3')); TOPN = int(os.environ.get('TOPN', '5')); LIMIT = int(os.environ.get('LIMIT', '24')); NPROC = int(os.environ.get('NPROC', '8'))
SHOPS = H.SHOPS


def ffile(stem, k, rid): return '%s/%s_o%df%d_%d.json' % (DIR, stem, STEP, k, rid)


def job(args):
    stem, k, rid, seed, shops, opp_seat = args
    r = H.play(seed, shops, opp_seat, force={STEP: rid})
    x = {'stem': stem, 'k': k, 'rid': rid, 'shops': shops, 'margin': r['margin'], 'won': r['won']}
    json.dump(x, open(ffile(stem, k, rid), 'w')); return x


if __name__ == '__main__':
    games = []
    for tf in sorted(glob.glob('%s/*_t%d.json' % (DIR, STEP))):
        r = json.load(open(tf)); stem = os.path.basename(tf)[:-len('_t%d.json' % STEP)]
        forced = [json.load(open(f)) for f in glob.glob('%s/%s_o%d_*.json' % (DIR, stem, STEP))]
        if len(forced) < 4 or not r.get('obs_at'): continue
        chosen = next((x['to'] for x in r['repicks'] if x['step'] == STEP), None)
        vals = (r.get('vals') or {}); vals = vals.get(str(STEP), vals.get(STEP, {}))
        order = [int(k) for k, v in sorted(vals.items(), key=lambda kv: -kv[1])]
        truth = {int(x['rid']): x['margin'] for x in forced}
        if chosen is not None: truth[int(chosen)] = r['margin']
        rids = ([int(chosen)] if chosen is not None else []) + [x for x in order if x in truth and x != chosen][:TOPN]
        known = list(((r['obs_at'].get('town') or {}).get('unlocked_shops')) or [])
        rng = random.Random(1000 + r['seed']); futs = [known + [rng.choice(SHOPS) for _ in range(8 - len(known))] for _ in range(F)]
        games.append({'stem': stem, 'seed': r['seed'], 'opp_seat': 1 - r['seat'], 'true_shops': r['shops'], 'known': known, 'futs': futs, 'rids': rids, 'truth': truth, 'won': r['won'], 'chosen': chosen})
    games = games[:LIMIT]
    tasks = [(g['stem'], k, rid, g['seed'], sh, g['opp_seat']) for g in games for k, sh in enumerate(g['futs']) for rid in g['rids'] if not os.path.exists(ffile(g['stem'], k, rid))]
    print('book 试点: %d 局 × %d 候选 × %d 未来;待跑 %d' % (len(games), TOPN + 1, F, len(tasks)), flush=True); t0 = time.time()
    if tasks:
        with mp.Pool(NPROC, maxtasksperchild=4) as pool: pool.map(job, tasks, chunksize=1)
    base_w = book_w = orc_w = n = 0; rand_w = 0.0; n_part = 0; n_short = 0
    for g in games:
        sc = {}
        for rid in g['rids']:
            ms = [json.load(open(ffile(g['stem'], k, rid)))['margin'] for k in range(F) if os.path.exists(ffile(g['stem'], k, rid))]
            if len(ms) == F: sc[rid] = sum(ms) / F
            else: n_part += 1
        if len(sc) < 2: n_short += 1; continue
        book = max(sc, key=lambda x: (sc[x], x == g['chosen'])); n += 1; base_w += g['won']; book_w += int(g['truth'][book] > 0); orc_w += int(max(g['truth'][x] for x in sc) > 0); rand_w += sum(1 for x in sc if g['truth'][x] > 0) / len(sc)
        print('  局 %s 已知店 %d: 基线 %s %+6.0f | book 选 %s 采样均 %+6.0f → 真实 %+6.0f %s | 候选真实: %s' % (g['stem'], len(g['known']), g['chosen'], g['truth'][g['chosen']] if g['chosen'] in g['truth'] else float('nan'), book, sc[book], g['truth'][book], '胜' if g['truth'][book] > 0 else '负',
              ' '.join('%s:%+.1fk(采%+.1fk)' % (x, g['truth'][x] / 1000, sc[x] / 1000) for x in sc)), flush=True)
    # 0924 期望-n 断言:不完整的局/候选不许静默丢弃后照常出汇总(截断跑 = n 变小 + 点估计为正 = 假 PASS)
    print('【期望-n】局 期望 %d / 实际入汇总 %d / 候选不足被跳过 %d | 不完整候选 %d' % (len(games), n, n_short, n_part), flush=True)
    if (n < len(games) or n_part) and os.environ.get('ALLOW_PARTIAL', '0') != '1':
        print('⛔ 不完整 —— 拒绝出判据(设 ALLOW_PARTIAL=1 只作诊断)'); sys.exit(3)
    if n: print('汇总 %d 局: 基线胜 %d | book 选法胜 %d | 随机挑期望 %.1f | 神谕(真未来最优)胜 %d  [%.0fs]' % (n, base_w, book_w, rand_w, orc_w, time.time() - t0))
