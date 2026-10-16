# -*- coding: utf-8 -*-
"""读 plan_ab_out.json, 报配对差: 我方钱 / 对手钱 / 钱差 / 花费 / 丢弃 / 计划填充率。"""
import json, os, statistics as st, sys

f = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/kaggriculture/mpc_lab/plan_ab_out.json'
R = json.load(open(f))
ORDER = ['parent_vN22a', 'T0_noplan', 'T1_self_h_m0', 'T1_issued_h_m0', 'T1_self_d_m0', 'T1_self_d_m1',
         'T2_r5s4_h_m0', 'T2_r5s4_h_m1', 'T2_r5s4_d_m0', 'T2_r5s4_d_m1',
         'T3_keiz_h_m0', 'T3_keiz_h_m1', 'T3_keiz_d_m0', 'T3_keiz_d_m1',
         'T4_lp_diff_m0', 'T4_lp_diff_m1', 'T5_lp_own_m0', 'T5_lp_own_m1',
         'T6_night2123', 'T6_night21']
names = [n for n in ORDER if n in R] + [n for n in R if n not in ORDER]
par = R['parent_vN22a']


def pair(r, key, sign=1):
    v = [sign * (x[key] - y[key]) for x, y in zip(r, par)]
    se = st.stdev(v) / len(v) ** 0.5 if len(v) > 1 else 0.0
    return st.mean(v), se, sum(1 for u in v if u > 0), len(v)


hdr = '%-16s %11s %11s %11s | %9s %8s %7s %7s' % (
    '配置', 'Δ我方钱', 'Δ对手钱', 'Δ钱差', 'Δ总花费', '丢弃/局', '填充率', '卖出件')
print(hdr); print('-' * len(hdr))
for n in names:
    r = R[n]
    dm = pair(r, 'me'); do = pair(r, 'opp')
    dd = [(x['me'] - x['opp']) - (y['me'] - y['opp']) for x, y in zip(r, par)]
    sed = st.stdev(dd) / len(dd) ** 0.5 if len(dd) > 1 else 0.0
    dsp = st.mean(x['spend'] - y['spend'] for x, y in zip(r, par))
    ask = sum(x['ps']['ask'] for x in r); got = sum(x['ps']['got'] for x in r)
    fill = ('%6.1f%%' % (100.0 * got / ask)) if ask else '     -'
    print('%-16s %+7.0f±%-4.0f %+7.0f±%-4.0f %+7.0f±%-4.0f | %+9.0f %8.1f %7s %7.0f' % (
        n, dm[0], dm[1], do[0], do[1], st.mean(dd), sed, dsp,
        st.mean(x['disc'] for x in r), fill, st.mean(x['sold_units'] for x in r)))

print('\n逐带明细(Δ钱差 vs 父):')
tapes = [x['tape'][:9] for x in par]
print('%-16s %s' % ('配置', ' '.join('%9s' % t for t in tapes)))
for n in names:
    if n == 'parent_vN22a':
        print('%-16s %s' % (n, ' '.join('%9.0f' % (x['me'] - x['opp']) for x in R[n])))
        continue
    dd = [(x['me'] - x['opp']) - (y['me'] - y['opp']) for x, y in zip(R[n], par)]
    print('%-16s %s' % (n, ' '.join('%+9.0f' % v for v in dd)))
