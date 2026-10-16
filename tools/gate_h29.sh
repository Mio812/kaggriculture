#!/bin/bash
# 0926 h29 = h28 + 同底盘镜像跳过 144 步再选(走我方 d6 人群表路线;tools/patch_sm144.py)。
#   预注册: 对裸 tetsutani 两网格(924/925)h29 vs h28 逐局配对, 期望得分(胜 1 / 平 0.5)与 McNemar(胜 vs 非胜)双报;合并 z ≥ +1.96 算改进, z ≤ −1.96 算有害。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h29.log
until grep -q "h28 完成" $A/_gate_h28.log 2>/dev/null; do sleep 20; done
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
  OPP=$TET OUT=$A/selfm_g${gs}_h29 NAME=selfm_g${gs}_h29 GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h29_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r['shops']))] = r
    return out
def res(r):
    m = r['opp_bank'] - r['bank']; return 1.0 if m > 0 else (0.5 if m == 0 else 0.0)
tot = {'h28': [0, 0, 0], 'h29': [0, 0, 0]}; oa = ob = 0; ds = []
for g in ('924', '925'):
    A, B = load('$A/selfm_g%s_h28' % g), load('$A/selfm_g%s_h29' % g)
    for k in set(A) & set(B):
        a, b = res(A[k]), res(B[k]); ds.append(b - a)
        for nm, v in (('h28', a), ('h29', b)): tot[nm][0 if v == 1 else (1 if v == 0.5 else 2)] += 1
        oa += a == 1 and b != 1; ob += b == 1 and a != 1
n = len(ds); sd = (sum((x - sum(ds) / n) ** 2 for x in ds) / max(1, n - 1)) ** 0.5
print('== h28 胜/平/负 %s | h29 胜/平/负 %s | %d 局' % (tot['h28'], tot['h29'], n))
print('== 期望得分差(h29 − h28) %+.3f ± %.3f(z %+.2f)| McNemar(胜): 只 h28 %d / 只 h29 %d ⇒ z %+.2f' % (sum(ds) / n, sd / n ** 0.5, (sum(ds) / n) / (sd / n ** 0.5 + 1e-9), oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob))))
PYEOF
echo "[$(date +%H:%M:%S)] h29 完成" >> $LOG
