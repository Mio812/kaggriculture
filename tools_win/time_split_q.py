import json, glob, os, statistics as st
rows = []
for f in sorted(glob.glob('/mnt/d/kaggle/data/ladder_55977538/1*.json')):
    rep = json.load(open(f)); info = rep.get('info', {}); steps = rep['steps']
    names = info.get('TeamNames') or []
    me = next((i for i, nm in enumerate(names) if 'mio' in str(nm).lower()), 0)
    per_day = []
    for d in range(30):
        t = min(len(steps) - 1, d * 24 + 23); farms = steps[t][0]['observation']['farms']
        per_day.append((farms[me]['money'], farms[1 - me]['money']))
    fin = per_day[-1]; rows.append((os.path.basename(f), str(names[1 - me]) if names else '?', fin[0] > fin[1], per_day))
print('局数', len(rows), '胜', sum(r[2] for r in rows))
def inc(r, d, s): return r[3][d][s] - (r[3][d - 3][s] if d >= 3 else 0)
for grp, lab in ((True, '赢局'), (False, '输局')):
    rs = [r for r in rows if r[2] == grp]
    if not rs: continue
    print('--', lab, len(rs), '局: 每 3 天末 钱差(我-对) | 我方钱 | 对方钱 均值')
    line = ['d%02d %+6.0f|%6.0f|%6.0f' % (d, st.mean(r[3][d][0] - r[3][d][1] for r in rs), st.mean(r[3][d][0] for r in rs), st.mean(r[3][d][1] for r in rs)) for d in range(2, 30, 3)]
    print('  ' + '  '.join(line[:5])); print('  ' + '  '.join(line[5:]))
    print('  每 3 天段 增量差(我-对): ' + '  '.join('d%02d-%02d %+6.0f' % (max(0, d - 2), d, st.mean(inc(r, d, 0) - inc(r, d, 1) for r in rs)) for d in range(2, 30, 3)))
opens = [(r[0][:9], r[1][:14], next((d for d in range(30) if r[3][d][0] - r[3][d][1] < -5000), None), r[3][-1][0] - r[3][-1][1]) for r in rows if not r[2]]
print('输局缺口打开日(钱差首次 < -5k):')
for o in opens: print('  ', o)
