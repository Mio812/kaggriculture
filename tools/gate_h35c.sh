#!/bin/bash
# 0926 h35c = h35 但 d6 逐格相同即用原生对手模型(不论钱差)且永不上锁(MLOCK_LEAD 1e9)。自镜像局与 h35 构造上相同(钱差 0 局本就不锁)。
#   本闸 = 伤害检查: V57 / v13 活打(网格 924, 128 局;这两族 d6 我方领先 +77~90, h26 在此上锁 92.2% / 97.7%), 与 h26 逐局配对。
#   预注册: 两池合并 z > −1.96 = 不伤(可进天梯验证);≤ −1.96 = 伤, 不用。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h35c.log
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
for opp in v57:$V57 v13:$V13; do on=${opp%%:*}; of=${opp#*:}
  GRID_SEED=924 SEED0=4000001 OPP=$of OUT=$A/gate_${on}_g924_h35c NAME=gate_${on}_g924_h35c K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h35c_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  $PY intent/pair_live.py $A/gate_${on}_g924_h26 $A/gate_${on}_g924_h35c 2>&1 | head -1 >> $LOG
done
echo "[$(date +%H:%M:%S)] h35c 完成" >> $LOG
