#!/bin/bash
# 0927 h50(攻击型开局)验收:18 对手 × 32 局, 网格 924, 与 h49 配对。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h50.log
run() { OPP=$3 OUT=$A/h50_$2 NAME=h50_$2 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $1 > /dev/null 2>&1; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -1 | sed "s/^/$3 /" >> $LOG; }
H=$V/sub_vT7h50_tet.py
echo "[$(date +%H:%M:%S)] 开始 h50 md5 $(md5sum $H | cut -c1-8)" >> $LOG
for o in s1009:$D/ext_tetsutani_step1009_0927.py hL48T20np:$D/ext_s1009_hid_L48T20np.py v2:$D/ext_s1009_hid_v2.py v4:$D/ext_s1009_hid_L87.py v5:$D/ext_s1009_hid_L109.py hL4847:$D/ext_s1009_hid_L4847.py rep:$D/ext_opp16688159_rep.py \
         ars:$D/ext_arsgorynich_herdsafe_v3_0925.py ftf2:$D/ext_leoprovorov_ftf_v2_0927.py g4:$D/ext_guru_v4_0926.py tet:$D/ext_tetsutani_dpts_0925old.py v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py \
         flex:$D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py shep:$D/ext_haideptry_the_shepherds_ledger_herd_safe_sovereign.py hai:$D/ext_haideptry_the_2965_master_hybrid_engine.py song:$D/ext_leoprovorov_a_song_of_ice_and_fire_fixed_flexible.py hl74:$D/ext_harvest_ledger_v74_0927.py lynn59:$D/ext_lynn_idle_v59_0927.py; do
  on=${o%%:*}; of=${o#*:}; run $H $on $of; pair $A/h49_$on $A/h50_$on "[$on]"
done
echo "[$(date +%H:%M:%S)] h50 对局完成" >> $LOG
cp $H $D/sub_vT7h50_tet.py && $PY tools/precheck.py sub_vT7h50_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h50 完成" >> $LOG
