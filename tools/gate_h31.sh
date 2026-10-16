#!/bin/bash
# 0926 h31 = h28 + 换带门槛 J1C_MARGIN = 0.125(候选胜场比例须比当前路线高 2/16 才换)。预注册同 h30: 对裸 tetsutani 两网格 vs h28 逐局配对, 合并 z ≥ +1.96 = 改进。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h31.log
until grep -q "h30 完成" $A/_gate_h30.log 2>/dev/null; do sleep 20; done
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
  OPP=$TET OUT=$A/selfm_g${gs}_h31 NAME=selfm_g${gs}_h31 GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h31_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r['shops']))] = r
    return out
oa = ob = wa_t = wb_t = n = 0
for g in ('924', '925'):
    A, B = load('$A/selfm_g%s_h28' % g), load('$A/selfm_g%s_h31' % g)
    for k in set(A) & set(B):
        wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won']); n += 1; wa_t += wa; wb_t += wb; oa += wa and not wb; ob += wb and not wa
print('== h31 vs h28 两网格 %d 局: h28 胜 %d · h31 胜 %d | 只 h28 %d / 只 h31 %d ⇒ z %+.2f' % (n, wa_t, wb_t, oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob))))
PYEOF
echo "[$(date +%H:%M:%S)] h31 完成" >> $LOG
