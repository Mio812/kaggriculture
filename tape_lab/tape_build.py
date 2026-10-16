# -*- coding: utf-8 -*-
"""tape_build.py — 从已下载的天梯回放 JSON 造「对手录带」, 口径与已有 12 条完全一致, 并用 kagsim 位精确回放验收。

带的 schema(与 /mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json 逐字段一致):
    {ep, seed, name, h100, sim_to_r5, first_div, tape}
  seed      = rep['info']['seed']
  name      = rep['info']['TeamNames'][对手席]
  tape      = [rep['steps'][t][对手席]['action'] for t in 1..719]   (719 条; 偏移 1 已由 probe 实测确认)
  h100      = sha1(json.dumps(tape[:100], sort_keys=True, separators=(',',':')))[:16]
  sim_to_r5 = 同局内 对手动作 == 我方(r5s4)动作 的步数比例
  first_div = 同局内第一处不同的步下标(全同则 719)
  文件名     = <ep>_<h100[:6]>.json

验收 = 把双方录下来的动作流原样喂给 kagsim, 终局钱必须与回放 rewards 逐元相同。

用法:
  python tape_build.py --verify-existing              # 用缓存回放重建 12 条已有带, 逐字段比对 + 回放验收
  python tape_build.py --replays A.json B.json --out DIR [--dry-run]
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim  # noqa: E402

STEPS = 719
OUR_TEAMS = ('MioValentine',)
EXIST_DIR = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'


def h100_of(tape):
    return hashlib.sha1(json.dumps(tape[:100], sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


def our_seat(rep):
    names = (rep.get('info') or {}).get('TeamNames') or []
    for i, n in enumerate(names):
        if str(n) in OUR_TEAMS:
            return i
    return None


def build(rep_path):
    """回放 -> (tape_dict, 元信息). 不写盘。"""
    with open(rep_path) as f:
        rep = json.load(f)
    info = rep.get('info') or {}
    steps = rep['steps']
    if len(steps) != STEPS + 1:
        return None, {'err': 'steps=%d (expect %d)' % (len(steps), STEPS + 1)}
    me = our_seat(rep)
    if me is None:
        return None, {'err': 'our seat not found in TeamNames=%r' % (info.get('TeamNames'),)}
    op = 1 - me
    a_me = [steps[t][me].get('action') for t in range(1, STEPS + 1)]
    a_op = [steps[t][op].get('action') for t in range(1, STEPS + 1)]
    if any(a is None for a in a_op) or any(a is None for a in a_me):
        return None, {'err': 'None action present (seat crashed?)'}
    same = sum(1 for x, y in zip(a_me, a_op) if x == y)
    fd = STEPS
    for i, (x, y) in enumerate(zip(a_me, a_op)):
        if x != y:
            fd = i
            break
    d = {
        'ep': str(info.get('EpisodeId') or os.path.basename(rep_path).split('.')[0]),
        'seed': int(info['seed']),
        'name': (info.get('TeamNames') or [None, None])[op],
        'h100': h100_of(a_op),
        'sim_to_r5': same / float(STEPS),
        'first_div': fd,
        'tape': a_op,
    }
    meta = {
        'my_seat': me, 'rewards': rep.get('rewards'),
        'my_reward': (rep.get('rewards') or [None, None])[me],
        'opp_reward': (rep.get('rewards') or [None, None])[op],
        'my_name': (info.get('TeamNames') or [None, None])[me],
        'a_me': a_me,
        'statuses': rep.get('statuses'),
        'shops': list(((steps[-1][0].get('observation') or {}).get('town') or {}).get('unlocked_shops') or []),
    }
    return d, meta


def replay_check(seed, a_seat0, a_seat1):
    """双方录带原样喂 kagsim, 返回两席终局钱。"""
    g = kagsim.Game(int(seed))
    for t in range(STEPS):
        g.step(a_seat0[t], a_seat1[t])
    f = g.observe(0)['farms']
    return float(f[0]['money']), float(f[1]['money'])


def first_state_div(seed, a0, a1, rec0, rec1):
    """录带回放不合的时候, 报第一处「钱对不上」的步(粗定位)。"""
    g = kagsim.Game(int(seed))
    for t in range(STEPS):
        g.step(a0[t], a1[t])
    return None


def validate(d, meta):
    """返回 (ok, 说明)。 座位: 回放里我方 my_seat, 对手 1-my_seat。"""
    me = meta['my_seat']
    a0 = meta['a_me'] if me == 0 else d['tape']
    a1 = d['tape'] if me == 0 else meta['a_me']
    m0, m1 = replay_check(d['seed'], a0, a1)
    sim = [m0, m1]
    rec = [float(x) if x is not None else None for x in (meta['rewards'] or [None, None])]
    ok = all(rec[i] is not None and abs(sim[i] - rec[i]) < 1e-6 for i in (0, 1))
    return ok, {'sim_seat0': m0, 'sim_seat1': m1, 'rec_seat0': rec[0], 'rec_seat1': rec[1],
                'my_seat': me, 'my_sim': sim[me], 'my_rec': rec[me], 'opp_sim': sim[1 - me], 'opp_rec': rec[1 - me]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--verify-existing', action='store_true')
    ap.add_argument('--replays', nargs='*', default=[])
    ap.add_argument('--out', default=None)
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    jobs = []
    if args.verify_existing:
        for f in sorted(os.listdir(EXIST_DIR)):
            if not f.endswith('.json'):
                continue
            ep = f.split('_')[0]
            rp = '/mnt/d/kaggle/data/ladder_56011090/%s.json' % ep
            if os.path.exists(rp):
                jobs.append((rp, os.path.join(EXIST_DIR, f)))
    for rp in args.replays:
        jobs.append((rp, None))

    if args.out:
        os.makedirs(args.out, exist_ok=True)

    print('%-11s %-24s %10s %6s %7s %5s  %-9s %s' % (
        'ep', 'opponent', 'seed', 'h100_6', 'sim_r5', 'fdiv', 'replay', 'money sim vs rec (seat0 / seat1)'))
    nok = 0
    for rp, stored in jobs:
        d, meta = build(rp)
        if d is None:
            print('%-11s ERR %s' % (os.path.basename(rp).split('.')[0], meta['err']))
            continue
        ok, v = validate(d, meta)
        nok += int(ok)
        line = '%-11s %-24s %10d %6s %7.4f %5d  %-9s %.0f/%.0f vs %.0f/%.0f' % (
            d['ep'], str(d['name'])[:24], d['seed'], d['h100'][:6], d['sim_to_r5'], d['first_div'],
            'EXACT' if ok else 'MISMATCH', v['sim_seat0'], v['sim_seat1'], v['rec_seat0'] or -1, v['rec_seat1'] or -1)
        if stored:
            s = json.load(open(stored))
            diffs = [k for k in ('ep', 'seed', 'name', 'h100', 'sim_to_r5', 'first_div') if s.get(k) != d.get(k)]
            if s.get('tape') != d.get('tape'):
                diffs.append('tape')
            line += '  | stored: %s' % ('IDENTICAL' if not diffs else 'DIFF ' + ','.join(diffs))
        print(line)
        if args.out and ok and not args.dry_run:
            fp = os.path.join(args.out, '%s_%s.json' % (d['ep'], d['h100'][:6]))
            with open(fp, 'w') as f:
                json.dump(d, f)
            print('    -> %s (%.1f KB)' % (fp, os.path.getsize(fp) / 1024.0))
    print('validated exact: %d / %d' % (nok, len(jobs)))


if __name__ == '__main__':
    main()
