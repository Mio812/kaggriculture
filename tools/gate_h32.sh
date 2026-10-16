#!/bin/bash
# 0926 h32 = h28 + 同底盘镜像局 CXD 对手模型 = 对手原生路线本步市场单(tools/patch_cxdopp.py)。上限(真实当步卖单)= 150 → 165 / 256。
#   预注册: 对裸 tetsutani 两网格 vs h28 逐局配对合并 z ≥ +1.96 = 改进;另报占上限(+15 局)的比例。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h32.log
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
  OPP=$TET OUT=$A/selfm_g${gs}_h32 NAME=selfm_g${gs}_h32 GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h32_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/selfm_g${gs}_h28 $A/selfm_g${gs}_h32 2>&1 | head -1 >> $LOG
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
    A, B = load('$A/selfm_g%s_h28' % g), load('$A/selfm_g%s_h32' % g)
    for k in set(A) & set(B):
        wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won']); n += 1; wa_t += wa; wb_t += wb; oa += wa and not wb; ob += wb and not wa
print('== h32 vs h28 两网格 %d 局: h28 胜 %d · h32 胜 %d | 只 h28 %d / 只 h32 %d ⇒ z %+.2f | 占上限 %.0f%%' % (n, wa_t, wb_t, oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob)), 100 * (wb_t - wa_t) / 15.0))
PYEOF
echo "[$(date +%H:%M:%S)] h32 完成" >> $LOG
