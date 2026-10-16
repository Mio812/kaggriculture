#!/bin/bash
# 0927 h44 = h43 + 第二影子(arsgorynich herd-safe-v3 四回合预测族)(md5 59718837)。预注册:
#   ①对 ars 与 h43 同 64 局配对得分 z ≥ +1.96(上限 h43o 96.9%);②对 Step1009 / 旧 tetsutani / guru v4 / V57 与基线(h41b/h41c 同网格)配对各 z > −1.96;
#   ③precheck 4/4, 单步 p99 < 200 ms。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h44.log
run() { OPP=$2 OUT=$A/h44_$1 NAME=h44_$1 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7h44_tet.py > /dev/null 2>&1; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 >> $LOG; }
run ars $D/ext_arsgorynich_herdsafe_v3_0925.py;          pair $A/h43_ars $A/h44_ars
run s1009 $D/ext_tetsutani_step1009_0927.py;              pair $A/h41b_s1009_g924 $A/h44_s1009
run g4 $D/ext_guru_v4_0926.py;                            pair $A/fc_h41c_g4 $A/h44_g4
run tet $D/ext_tetsutani_dpts_0925old.py;                 pair $A/h41c_tet_g924 $A/h44_tet
run v57 $D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; pair $A/h41c_v57_g924 $A/h44_v57
echo "[$(date +%H:%M:%S)] h44 对局完成" >> $LOG
cp $V/sub_vT7h44_tet.py $D/sub_vT7h44_tet.py && $PY tools/precheck.py sub_vT7h44_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h44 完成" >> $LOG
