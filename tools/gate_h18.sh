#!/bin/bash
# 0924 h18 闸门:基线 h17 vs 候选(默认 h18b), 三池两臂同网格配对;全部落 /mnt/d, 最后出 gate_report(配对 + book 命中率 + 三层归因 + 队级符号检验)。
#   池:① V57 活打(网格 924, K=2, 128 局)② thomas v13 活打(同网格)③ 新鲜金牌区 elite0922 录带池(FIX_SHOPS, K=2 种子)
#   用法: CAND=sub_vT7h18b_tet.py TAG=h18b bash tools/gate_h18.sh
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis
CAND=${CAND:-sub_vT7h18b_tet.py}; TAG=${TAG:-h18b}; BASE=sub_vT7h17_tet.py; G=924; S0=4000001
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
for arm in h17:$BASE $TAG:$CAND; do
  nm=${arm%%:*}; pk=${arm#*:}
  for opp in v57:$V57 v13:$V13; do
    on=${opp%%:*}; of=${opp#*:}
    GRID_SEED=$G SEED0=$S0 OPP=$of OUT=$A/gate_${on}_g${G}_$nm NAME=gate_${on}_g${G}_$nm K=2 NPROC=8 RESUME=1 \
      $PY intent/record_live_pool.py $D/$pk 2>&1 | grep "对手胜" | cut -c1-120
  done
  FIX_SHOPS=1 K=2 NPROC=8 POOL_DIRS=ladder_opp_tapes_elite0922 OUT_DIR=$A/gate_elite0922_$nm \
    $PY intent/agent_vs_pool.py "$D/$pk" 2>&1 | grep "池胜率" | cut -c1-140
done
echo "================ 闸门报表 ================"
TEAMS=1 $PY intent/gate_report.py $A/gate_v57_g${G}_h17:$A/gate_v57_g${G}_$TAG $A/gate_v13_g${G}_h17:$A/gate_v13_g${G}_$TAG $A/gate_elite0922_h17:$A/gate_elite0922_$TAG
