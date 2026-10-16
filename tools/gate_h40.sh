#!/bin/bash
# 0926 h40 = h39 + 容错影子(md5 9373450f)。预注册:①V57 / v13 活打(领先组代表)与 h26 配对各 z > −1.96, 合并 z ≥ +1.96 才算改进;
#   ②自镜像网格 924 前 32 局与 h39 逐局相同(同版本克隆下库存残差恒 0 ⇒ 构造上相同, 验证实现无副作用)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h40.log
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
OPP=$TET OUT=$A/selfm_g924_h40 NAME=selfm_g924_h40 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7h40_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
$PY intent/pair_live.py $A/selfm_g924_h39 $A/selfm_g924_h40 2>&1 | head -2 >> $LOG
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
for opp in v57:$V57 v13:$V13; do on=${opp%%:*}; of=${opp#*:}
  GRID_SEED=924 SEED0=4000001 OPP=$of OUT=$A/gate_${on}_g924_h40 NAME=gate_${on}_g924_h40 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h40_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  $PY intent/pair_live.py $A/gate_${on}_g924_h26 $A/gate_${on}_g924_h40 2>&1 | head -2 >> $LOG
done
echo "[$(date +%H:%M:%S)] h40 完成" >> $LOG
