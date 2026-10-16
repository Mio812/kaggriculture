# -*- coding: utf-8 -*-
# 人群主干血统(d6 键 8ce01e427b/ec858a3b58 = vT7 本尊)在天梯上的落点:按对局当时的席位 rating 分段, 看血统占比 / 胜率 / 对血统与非血统的胜率。
#   数据 = tape_states.json(席位状态键)⋈ episodes.csv(episode_id, create_time, team_s, rating_s, bank_s)。用法: python intent/lineage_ladder_band.py [SINCE=2026-09-08]
import os, sys, json, csv, glob, collections
IDX = '/mnt/d/kaggle/data/index'
K144 = '8ce01e427b/ec858a3b58'
since = dict(kv.split('=', 1) for kv in sys.argv[1:] if '=' in kv).get('SINCE', '2026-09-01')
S = json.load(open(IDX + '/tape_states.json'))
cands = glob.glob('/mnt/d/kaggle/data/**/episodes.csv', recursive=True) + glob.glob('/home/mio/kaggriculture/ep*/episodes.csv')
print('episodes.csv:', cands)
rows = {}
for p in cands:
    for r in csv.DictReader(open(p, encoding='utf-8')):
        rows[str(r['episode_id'])] = r
def num(x):
    try: return float(x)
    except Exception: return None
seat_key = {}
for k, v in S.items():
    if v.get('144'):
        ep, s = k.rsplit('_s', 1); seat_key[(ep, int(s))] = v['144']['tiles_nw'] + '/' + v['144']['farmer']
recs = []
for (ep, s), key in seat_key.items():
    r = rows.get(ep)
    if not r or (r.get('create_time') or '')[:10] < since: continue
    rt = num(r.get('rating_%d' % s)); bk = num(r.get('bank_%d' % s)); ob = num(r.get('bank_%d' % (1 - s))); ort = num(r.get('rating_%d' % (1 - s)))
    if rt is None or bk is None or ob is None: continue
    okey = seat_key.get((ep, 1 - s))
    recs.append(dict(ep=ep, s=s, lin=key == K144, rt=rt, ort=ort, won=bk > ob, tie=bk == ob, olin=(okey == K144) if okey else None, date=(r.get('create_time') or '')[:10]))
print('席位 %d(since %s), 血统 %d' % (len(recs), since, sum(1 for x in recs if x['lin'])))
def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else float('nan')
for lab, sel in (('血统', [x for x in recs if x['lin']]), ('非血统', [x for x in recs if not x['lin']])):
    v = [x['rt'] for x in sel]
    print('%s n=%d rating 中位 %.0f p75 %.0f p90 %.0f p95 %.0f max %.0f' % (lab, len(v), q(v, .5), q(v, .75), q(v, .9), q(v, .95), max(v) if v else 0))
bands = [(2900, 9999), (2700, 2900), (2500, 2700), (2300, 2500), (2000, 2300), (0, 2000)]
print('%-10s %6s %6s %6s | %8s %10s %10s' % ('席位段', '席位', '血统', '占比', '血统胜率', '血统vs血统', '血统vs非血统'))
for lo, hi in bands:
    b = [x for x in recs if lo <= x['rt'] < hi]; L = [x for x in b if x['lin']]
    vl = [x for x in L if x['olin'] is True]; vn = [x for x in L if x['olin'] is False]
    wr = lambda v: ('%3.0f%% (%d)' % (100.0 * sum(x['won'] for x in v) / len(v), len(v))) if v else '-'
    print('%-10s %6d %6d %5.0f%% | %8s %10s %10s' % ('%d-%d' % (lo, hi), len(b), len(L), 100.0 * len(L) / max(1, len(b)), wr(L), wr(vl), wr(vn)))
# 对手也在高段时的血统胜率(双方 rating ≥ 2500)
hi = [x for x in recs if x['lin'] and x['rt'] >= 2500 and (x['ort'] or 0) >= 2500]
print('血统席位 rating≥2500 且对手≥2500: n=%d 胜率 %.0f%%, 其中对血统 %s / 对非血统 %s' % (len(hi), 100.0 * sum(x['won'] for x in hi) / max(1, len(hi)),
      ('%.0f%% (%d)' % (100.0 * sum(x['won'] for x in hi if x['olin'] is True) / max(1, sum(1 for x in hi if x['olin'] is True)), sum(1 for x in hi if x['olin'] is True))),
      ('%.0f%% (%d)' % (100.0 * sum(x['won'] for x in hi if x['olin'] is False) / max(1, sum(1 for x in hi if x['olin'] is False)), sum(1 for x in hi if x['olin'] is False)))))
dates = collections.Counter(x['date'] for x in recs); print('日期覆盖:', sorted(dates.items())[:3], '...', sorted(dates.items())[-3:])
