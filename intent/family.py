# -*- coding: utf-8 -*-
# 开局同族分析 —— thomastschinkel 95.5% notebook 的核心前提:
#   「A schedule that takes over at day six **inherits a farm it did not build**…
#    So I hashed the worker actions of the first six days of every replay and grouped them.
#    623 distinct openings; one covers 1,520 replays = 36%.
#    **Inside that group a splice is safe** … Outside of it you are gambling.」
#   「**Group your replays by their opening before you rank them by strength.**
#    A strong replay with no family is a dead end.」
#
# 我们 0910g 的 194 段零存活恰好违反了这两条(按 bank 排序取段, 且拼给不属于任何族的 vN22c)。
# 本脚本对本地语料做同样的分族, 找出最大族 —— 族内拼接才安全。
import os, sys, json, glob, csv, hashlib, collections

SEG = '/mnt/d/kaggle/data/index/segments'
G = '/mnt/d/kaggle/data/gold_pool'


def opening_hash(acts, n=144):
    """按前 n 步的【单位动作序列】做稳定哈希(市场动作不计:它受现金影响, 不决定农场形状)。"""
    h = hashlib.md5()
    for a in acts[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode('utf-8'))
        h.update(b';')
    return h.hexdigest()[:16]


if __name__ == '__main__':
    files = sorted(glob.glob(os.path.join(SEG, '*.json')))
    print('本地已挖开局段 %d 个' % len(files))
    fam = collections.defaultdict(list)
    meta = {}
    for f in files:
        d = json.load(open(f))
        hh = opening_hash(d['acts'])
        fam[hh].append(os.path.basename(f))
        meta[os.path.basename(f)] = (d.get('ep'), d.get('seat'), d.get('team'), d.get('rating'), d.get('bank'))
    sz = sorted(((len(v), k) for k, v in fam.items()), reverse=True)
    print('不同开局 %d 个;最大族 %d 条(占 %.0f%%)' % (len(fam), sz[0][0], 100.0 * sz[0][0] / len(files)))
    print()
    print('%-6s %-18s %8s %s' % ('族大小', '开局哈希', '最高bank', '成员(前6)'))
    for n, k in sz[:10]:
        mem = fam[k]
        banks = sorted((meta[m][4] or 0) for m in mem)
        print('%-6d %-18s %8.0f %s' % (n, k, banks[-1], ' '.join(m[4:-5] for m in mem[:6])))
    # 落地最大族的成员清单, 供后续挖整局路线
    best = fam[sz[0][1]]
    out = [{'seg': m, 'ep': meta[m][0], 'seat': meta[m][1], 'team': meta[m][2],
            'rating': meta[m][3], 'bank': meta[m][4]} for m in best]
    out.sort(key=lambda r: -(r['bank'] or 0))
    json.dump({'hash': sz[0][1], 'members': out}, open('/mnt/d/kaggle/data/index/family_top.json', 'w'))
    print()
    print('最大族成员(按 bank 排):')
    for r in out[:12]:
        print('  ep %s 席%s  team %s  rating %s  bank %.0f' % (r['ep'], r['seat'], r['team'], r['rating'], r['bank'] or 0))
    print()
    print('=> 已落地 /mnt/d/kaggle/data/index/family_top.json(%d 名成员)' % len(out))
