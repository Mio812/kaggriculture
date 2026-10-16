import json, statistics as st, os
BASE = '/mnt/d/kaggle/kaggriculture/timing_lab'
KEYS = {
    'parent': '{}',
    'V1': '{"hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}',
    'V2': '{"hold_sell": "TOMATO:21,EGG:21"}',
    'V3': '{"hold_sell": "STRAWBERRY:17"}',
    'V1m0': '{"hold_drop_mode": 0, "hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}',
    'V1k4': '{"hold_k": 4.0, "hold_sell": "STRAWBERRY:17,TOMATO:21,EGG:21"}',
}


def load(mode):
    p = os.path.join(BASE, 'out_%s.json' % mode)
    return json.load(open(p)) if os.path.exists(p) else None


def paired(mode, arm):
    R = load(mode)
    if R is None or KEYS[arm] not in R or KEYS['parent'] not in R: return None
    cells = sorted(R[KEYS['parent']].keys())
    d = [R[KEYS[arm]][c]['me'] - R[KEYS[arm]][c]['opp'] for c in cells]
    dp = [R[KEYS['parent']][c]['me'] - R[KEYS['parent']][c]['opp'] for c in cells]
    dme = [R[KEYS[arm]][c]['me'] - R[KEYS['parent']][c]['me'] for c in cells]
    dop = [R[KEYS[arm]][c]['opp'] - R[KEYS['parent']][c]['opp'] for c in cells]
    return [a - b for a, b in zip(d, dp)], dme, dop


def fmt(v):
    if not v: return '  n/a'
    m = st.mean(v); s = st.stdev(v) / len(v) ** 0.5 if len(v) > 1 else 0.0
    return '%+8.0f ± %-6.0f (n=%3d, %2d/%2d 正)' % (m, s, len(v), sum(1 for x in v if x > 0), len(v))


print('== 配对 Δ钱差 vs 父版本 vN22a (每局 $) ==')
for arm in ('V1', 'V2', 'V3', 'V1m0', 'V1k4'):
    rows = []
    pooled = []
    for mode in ('R1A', 'R1B', 'R2'):
        r = paired(mode, arm)
        if r is None: continue
        rows.append((mode, r))
        if mode in ('R1A', 'R1B'): pooled += r[0]
    if not rows: continue
    print('\n-- %s --' % arm)
    for mode, (dd, dme, dop) in rows:
        print('  %-4s Δ钱差 %s | 我方Δ钱 %+7.0f ± %-5.0f  对手Δ钱 %+7.0f ± %-5.0f' % (
            mode, fmt(dd), st.mean(dme), st.stdev(dme) / len(dme) ** 0.5, st.mean(dop), st.stdev(dop) / len(dop) ** 0.5))
    if pooled:
        m = st.mean(pooled); s = st.stdev(pooled) / len(pooled) ** 0.5
        print('  R1A+R1B 合并(34 条录带): %+8.0f ± %-6.0f  (模型预言 +1247 ± 174; z 对模型 = %+.2f)' % (m, s, (m - 1247) / s))

R3 = load('R3')
if R3:
    print('\n== R3 镜像 vs vN22a 本尊 (否决闸, 48 局) ==')
    for arm in ('V1', 'V2', 'V3', 'V1m0', 'V1k4'):
        k = KEYS[arm]
        if k not in R3: continue
        cells = sorted(R3[k].keys())
        d = [R3[k][c]['me'] - R3[k][c]['opp'] for c in cells]
        print('  %-5s 钱差 %+7.0f ± %-6.0f  胜 %2d/%2d  我方 %7.0f 对方 %7.0f' % (
            arm, st.mean(d), st.stdev(d) / len(d) ** 0.5, sum(1 for x in d if x > 0), len(d),
            st.mean(R3[k][c]['me'] for c in cells), st.mean(R3[k][c]['opp'] for c in cells)))
