# -*- coding: utf-8 -*-
"""tape_report.py — 新造带的汇总表 + 开环性(逐步比)体检。

  1) 每条新带: ep / 对手 / 评分 / seed / 我方 W-L 与双方钱 / h100 / sim_to_r5 / first_div
  2) h100 家族聚类(首 100 步相同 = 同一份脚本的同一个开局)
  3) 同族跨局逐步比: 相同步比例 + 首分叉 —— 高比例 = 开环(带对城/对手不敏感), 低 = 反应式
  4) 新带 vs 已有 12 条带的最近邻(防重复入池)
"""
import json
import os
import collections

NEW = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'
OLD = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
LIST_RAW = '/mnt/d/kaggle/data/ladder_56011090/listepisodes_raw_0906.json'
SUB = 56011090


def load(d):
    out = {}
    for f in sorted(os.listdir(d)):
        if f.endswith('.json'):
            j = json.load(open(os.path.join(d, f)))
            out[j['ep']] = j
    return out


def rows():
    j = json.load(open(LIST_RAW))
    r = {}
    for ep in j.get('episodes', []):
        ags = ep.get('agents', [])
        me = next((a for a in ags if a.get('submissionId') == SUB), None)
        op = next((a for a in ags if a.get('submissionId') != SUB), None)
        if not me or not op:
            continue
        r[str(ep['id'])] = {'end': ep.get('endTime', ''), 'my_reward': float(me.get('reward') or 0),
                            'my_score': float(me.get('updatedScore') or 0),
                            'opp_reward': float(op.get('reward') or 0), 'opp_score': float(op.get('updatedScore') or 0),
                            'opp_sub': op.get('submissionId'), 'opp_team': op.get('teamId')}
    return r


def cmp_tape(a, b):
    n = min(len(a), len(b))
    same = sum(1 for i in range(n) if a[i] == b[i])
    fd = n
    for i in range(n):
        if a[i] != b[i]:
            fd = i
            break
    return same / float(n), fd


def main():
    new = load(NEW)
    old = load(OLD)
    R = rows()
    print('=== 新造带 %d 条(全部通过位精确回放验收) ===' % len(new))
    hdr = '%-11s %-22s %6s %11s %8s %8s %2s %8s %7s %5s' % (
        'ep', '对手', '对手分', 'seed', '我方钱', '对手钱', 'WL', 'h100', 'sim_r5', 'fdiv')
    print(hdr)
    print('-' * len(hdr))
    for ep in sorted(new):
        d = new[ep]
        r = R.get(ep, {})
        wl = 'W' if r.get('my_reward', 0) > r.get('opp_reward', 0) else 'L'
        print('%-11s %-22s %6.0f %11d %8.0f %8.0f %2s %8s %7.4f %5d' % (
            ep, str(d['name'])[:22], r.get('opp_score', -1), d['seed'], r.get('my_reward', -1),
            r.get('opp_reward', -1), wl, d['h100'][:8], d['sim_to_r5'], d['first_div']))

    allt = {}
    for ep, d in list(old.items()):
        allt[ep] = ('OLD', d)
    for ep, d in list(new.items()):
        allt[ep] = ('NEW', d)
    fam = collections.defaultdict(list)
    for ep, (tag, d) in allt.items():
        fam[d['h100']].append((ep, tag, d))
    print()
    print('=== h100 家族(首 100 步指纹), 共 %d 族 / %d 条带 ===' % (len(fam), len(allt)))
    for h, g in sorted(fam.items(), key=lambda kv: -len(kv[1])):
        names = ', '.join('%s(%s,%s)' % (str(d['name'])[:16], tag, ep) for ep, tag, d in sorted(g))
        print('  %s  n=%d  %s' % (h[:8], len(g), names))

    print()
    print('=== 同族跨局逐步比(相同步比例 / 首分叉) —— 高=开环, 低=反应式 ===')
    for h, g in sorted(fam.items(), key=lambda kv: -len(kv[1])):
        if len(g) < 2:
            continue
        g = sorted(g)
        print('  族 %s (n=%d):' % (h[:8], len(g)))
        for i in range(len(g)):
            for k in range(i + 1, len(g)):
                s, fd = cmp_tape(g[i][2]['tape'], g[k][2]['tape'])
                print('    %s %-16s vs %s %-16s  same=%5.1f%%  first_div=%3d  (seed %d / %d)' % (
                    g[i][0], str(g[i][2]['name'])[:16], g[k][0], str(g[k][2]['name'])[:16], 100 * s, fd,
                    g[i][2]['seed'], g[k][2]['seed']))

    print()
    print('=== 每条新带 vs 已有 12 条的最近邻(防重复) ===')
    for ep in sorted(new):
        d = new[ep]
        best = max(((cmp_tape(d['tape'], o['tape'])[0], oep, o['name']) for oep, o in old.items()), default=(0, '-', '-'))
        print('  %s %-20s 最近邻 %s %-20s same=%.1f%%' % (ep, str(d['name'])[:20], best[1], str(best[2])[:20], 100 * best[0]))


if __name__ == '__main__':
    main()
