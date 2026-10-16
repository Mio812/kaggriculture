#!/bin/bash
# 0925 夜 h26 = h23c(镜像锁 容差 4, 216/288/360 复核)+ h25 的按步预算(144:20 / 216:12 / 288:8 / 360:8 + 溢出池封顶)。两项各自过了自己的闸(h23c 四池 z +6.28;h25 本地不伤 z +1.46)。
#   本闸只查叠加是否互相干扰: 四池对 h20(同 gate_vs_h20)+ 与 h23c 逐局配对(预注册: h26 vs h23c 四池合并 z > −1.96)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; A=/mnt/d/kaggle/data/analysis
CAND=../../../../mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h26_tet.py TAG=h26 bash tools/gate_vs_h20.sh
echo "== h26 vs h23c 配对 ==" >> $A/_gate_h26_vs_h20.log
for p in gate_v57_g924 gate_v13_g924 gate_elite0924 gate_mine; do $PY intent/pair_live.py $A/${p}_h23c $A/${p}_h26 2>&1 | head -1 >> $A/_gate_h26_vs_h20.log; done
echo "h26 全部完成" >> $A/_gate_h26_vs_h20.log
