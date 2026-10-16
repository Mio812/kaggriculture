#!/bin/bash
# 0927 USER「和 h41c 比呢」:补齐 h41c 与 h49 在同一网格(924, 前 32 局)上的全部对手格, 逐对手配对。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h41c_vs_h49.log
run() { OPP=$4 OUT=$A/$1 NAME=$1 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; echo "[$(date +%H:%M:%S)] $1 完成" >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
H41=$V/sub_vT7h41c_tet.py; H49=$V/sub_vT7h49_tet.py
run h41c_s1009_g924 $H41 s1009 $D/ext_tetsutani_step1009_0927.py
for o in v2:$D/ext_s1009_hid_v2.py v4:$D/ext_s1009_hid_L87.py v5:$D/ext_s1009_hid_L109.py hL4847:$D/ext_s1009_hid_L4847.py hL48T20np:$D/ext_s1009_hid_L48T20np.py flex:$D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py hl74:$D/ext_harvest_ledger_v74_0927.py lynn59:$D/ext_lynn_idle_v59_0927.py; do on=${o%%:*}; of=${o#*:}
  run h41c_$on $H41 $on $of; done
for o in ftf2:$D/ext_leoprovorov_ftf_v2_0927.py shep:$D/ext_haideptry_the_shepherds_ledger_herd_safe_sovereign.py hai:$D/ext_haideptry_the_2965_master_hybrid_engine.py song:$D/ext_leoprovorov_a_song_of_ice_and_fire_fixed_flexible.py v2:$D/ext_s1009_hid_v2.py v5:$D/ext_s1009_hid_L109.py hL4847:$D/ext_s1009_hid_L4847.py; do on=${o%%:*}; of=${o#*:}
  run h49_$on $H49 $on $of; done
echo "[$(date +%H:%M:%S)] 全部完成" >> $LOG
