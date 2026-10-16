# -*- coding: utf-8 -*-
# 前 100 录带分族(开局 144 步单位动作哈希, 见 intent/family.py)+ 每族强度;落地 /mnt/d/kaggle/data/index/tape_families.json
import os, sys, json, glob, collections, hashlib
AN = '/mnt/d/kaggle/data/analysis'
DIRS = ('ladder_opp_tapes_top100', 'ladder_opp_tapes_top', 'ladder_opp_tapes_new')


def opening_hash(acts, n=144):
    h = hashlib.md5()
    for a in acts[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode('utf-8')); h.update(b';')
    return h.hexdigest()[:16]


rows = []
for d in DIRS:
    for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
        j = json.load(open(f))
        if j.get('seat') is None or len(j.get('tape') or []) < 719:
            continue
        for n in (72, 144, 216):
            j['h%d' % n] = opening_hash(j['tape'], n)
        rows.append(dict(file=f, dir=d, seat=j['seat'], name=j.get('name'), bank=j.get('bank') or 0, opp_bank=j.get('opp_bank') or 0,
                         won=j.get('won'), lb=j.get('lb_score'), day=j.get('day'), h72=j['h72'], h144=j['h144'], h216=j['h216'], seed=j.get('seed')))
print('可用录带(有席位) %d' % len(rows))
for n in (72, 144, 216):
    fam = collections.defaultdict(list)
    for r in rows: fam[(r['seat'], r['h%d' % n])].append(r)
    sz = sorted(fam.items(), key=lambda kv: -len(kv[1]))
    print('前 %d 步开局族:%d 个;最大 %d 条' % (n, len(fam), len(sz[0][1])))
    if n == 144:
        for (seat, h), mem in sz[:8]:
            banks = sorted(m['bank'] for m in mem)
            print('  席%d %s 族 %2d 条 bank 中位 %6.0f 最高 %6.0f 胜 %d  队伍 %s' % (seat, h, len(mem), banks[len(banks) // 2], banks[-1], sum(1 for m in mem if m['won']),
                  ','.join(sorted(set(m['name'][:10] for m in mem))[:5])))
fam = collections.defaultdict(list)
for r in rows: fam[(r['seat'], r['h144'])].append(r)
json.dump({'%d|%s' % k: v for k, v in fam.items()}, open('/mnt/d/kaggle/data/index/tape_families.json', 'w'), ensure_ascii=False)
print('落地 tape_families.json')
