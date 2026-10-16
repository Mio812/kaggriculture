#!/bin/bash
# 0926 h28 = h26 + front_run 对手路线修复(_hy_opp_plan 补底盘原生路由的 _V92_TABLE 覆盖;tools/patch_opp92.py, md5 0d495ca8)。
#   只影响同底盘镜像局里前两店含毛线店的局(~23%)。预注册: 对裸 tetsutani 两网格(924/925)h28 vs h26 逐局配对合并 z > −1.96(不伤), 另报毛线店子集的配对差。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h28.log
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for g in 924:4000001 925:5000001; do gs=${g%%:*}; s0=${g#*:}
  OPP=$TET OUT=$A/selfm_g${gs}_h28 NAME=selfm_g${gs}_h28 GRID_SEED=$gs SEED0=$s0 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h28_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/selfm_g${gs}_h26 $A/selfm_g${gs}_h28 2>&1 | head -1 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, math
def load(d):
    out = {}
    for f in glob.glob(d + '/*.json'):
        r = json.load(open(f)); out[(r['seed'], r['seat'], '|'.join(r['shops']))] = r
    return out
for sub in ('全部', '毛线店对'):
    oa = ob = n = 0
    for g in ('924', '925'):
        A, B = load('$A/selfm_g%s_h26' % g), load('$A/selfm_g%s_h28' % g)
        for k in set(A) & set(B):
            if sub == '毛线店对' and 'YARN_STORE' not in A[k]['shops'][:2]: continue
            n += 1; wa, wb = 1 - int(A[k]['won']), 1 - int(B[k]['won']); oa += wa and not wb; ob += wb and not wa
    print('== %s %d 局: 只 h26 赢 %d / 只 h28 赢 %d ⇒ z %+.2f' % (sub, n, oa, ob, (ob - oa) / math.sqrt(max(1, oa + ob))))
PYEOF
echo "[$(date +%H:%M:%S)] h28 完成" >> $LOG
