#!/bin/bash
# 0925 h23c = h20 + 镜像锁(容差 4 格, 216/288/360 每个再选步复核, 超容差即解锁照常再选;tools/patch_mlock.py literal 4 216,288,360, md5 1ffd7b83)。
#   背景: h23(只在 216 复核、逐格相同)四池 z +5.97 通过, 但对打 h17 67/128 vs h20 103/128(z −5.31)否决 —— h17 多在 d12-16 才分叉, 216 一次复核抓不到。
#   预注册: 主判据 = 四池对 h20 合并 McNemar 双侧 p<0.05 且候选领先, 无一池 z<-1.96;
#           否决 1 = 对打 h17 不许显著差于 h20(配对 z>-1.96);否决 2 = 对打裸 tetsutani(自镜像)不许显著差于 h20(配对 z>-1.96)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis
until ! pgrep -f "[s]elfmirror_0925.sh" >/dev/null; do sleep 20; done
CAND=../../../../mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23c_tet.py
CAND=$CAND TAG=h23c bash tools/gate_vs_h20.sh
PK=/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23c_tet.py
OPP=$D/sub_vT7h17_tet.py OUT=$A/h2h_h23c_vs_h17 NAME=h2h_h23c_vs_h17 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $PK 2>&1 | grep "对手胜" | cut -c1-120 >> $A/_gate_h23c_vs_h20.log
OPP=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py OUT=$A/h2h_h23c_vs_tet NAME=h2h_h23c_vs_tet GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $PK 2>&1 | grep "对手胜" | cut -c1-120 >> $A/_gate_h23c_vs_h20.log
echo "== 否决项配对 ==" >> $A/_gate_h23c_vs_h20.log
$PY intent/pair_live.py $A/h2h_h20_vs_h17 $A/h2h_h23c_vs_h17 >> $A/_gate_h23c_vs_h20.log 2>&1
$PY intent/pair_live.py $A/h2h_h20_vs_tet $A/h2h_h23c_vs_tet >> $A/_gate_h23c_vs_h20.log 2>&1
echo "h23c 全部完成" >> $A/_gate_h23c_vs_h20.log
