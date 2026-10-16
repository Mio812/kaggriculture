#!/bin/bash
# 0925 候选对 h20 的四池配对闸门(Code/Discussion 学习后的版本):
#   ① V57 活打(网格 924, K=2, 128)② thomas v13 活打(同网格)③ 新鲜金牌区 elite0924(09-23/24 日包, FIX_SHOPS, K=2)④ 低分段 = 我方天梯对手录带 ladder_opp_tapes_mine(K=1)——「要能爬上去」
#   基线臂 h20 已有的池直接复用(RESUME / 已存在目录)。预注册:四池合并 McNemar 候选领先 p<0.025(今天两个候选)、无一池 z<-1.96、低分段池点估计不为负。
#   用法: CAND=sub_vT7h21_tet.py TAG=h21 bash tools/gate_vs_h20.sh
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis
CAND=${CAND:?}; TAG=${TAG:?}; LOG=$A/_gate_${TAG}_vs_h20.log; : > $LOG
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
for arm in h20:sub_vT7h20_tet.py $TAG:$CAND; do nm=${arm%%:*}; pk=${arm#*:}
  for opp in v57:$V57 v13:$V13; do on=${opp%%:*}; of=${opp#*:}
    GRID_SEED=924 SEED0=4000001 OPP=$of OUT=$A/gate_${on}_g924_$nm NAME=gate_${on}_g924_$nm K=2 NPROC=8 RESUME=1 \
      $PY intent/record_live_pool.py $D/$pk 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  done
  for pool in ladder_opp_tapes_elite0924:elite0924:2 ladder_opp_tapes_mine:mine:1; do pd=${pool%%:*}; rest=${pool#*:}; pn=${rest%%:*}; kk=${rest#*:}
    if [ "$(ls $A/gate_${pn}_$nm 2>/dev/null | grep -c json)" -lt 1 ]; then
      FIX_SHOPS=1 K=$kk NPROC=8 POOL_DIRS=$pd OUT_DIR=$A/gate_${pn}_$nm $PY intent/agent_vs_pool.py "$D/$pk" 2>&1 | grep "池胜率" | cut -c1-120 >> $LOG
    fi
  done
done
echo "================ 四池配对 h20 vs $TAG ================" >> $LOG
TEAMS=1 $PY intent/gate_report.py $A/gate_v57_g924_h20:$A/gate_v57_g924_$TAG $A/gate_v13_g924_h20:$A/gate_v13_g924_$TAG $A/gate_elite0924_h20:$A/gate_elite0924_$TAG $A/gate_mine_h20:$A/gate_mine_$TAG >> $LOG 2>&1
echo "$TAG 闸门完成" >> $LOG
