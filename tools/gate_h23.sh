#!/bin/bash
# 0925 h23 = h20 + 镜像锁(tools/patch_mlock.py, md5 bdd6cdab)。预注册:
#   主判据: 四池(V57 / v13 活打 网格 924;金牌区 elite0924;低分段 mine)对 h20 合并 McNemar 双侧 p<0.05 且候选领先, 无一池 z<-1.96
#   否决项: 直接对打 h17(网格 924, 128 局)h23 胜率不许显著低于 h20(与 h2h_h20_vs_h17 配对 z>-1.96)
#   诊断: 各池 144 步上锁率、216 步保持/解锁率(记录里的 our_mlock)
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis
CAND=../../../../mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23_tet.py
CAND=$CAND TAG=h23 bash tools/gate_vs_h20.sh
tail -12 $A/_gate_h23_vs_h20.log
OPP=$D/sub_vT7h17_tet.py OUT=$A/h2h_h23_vs_h17 NAME=h2h_h23_vs_h17 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 \
  $PY intent/record_live_pool.py /mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $A/_gate_h23_vs_h20.log
echo "h23 全部完成" >> $A/_gate_h23_vs_h20.log
