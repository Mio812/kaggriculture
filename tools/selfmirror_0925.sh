#!/bin/bash
# 0925 自镜像: 对手 = 裸 tetsutani 底盘(与我方同底盘, guru master-engine-v3 同文件, 天梯上很可能有人直接交)。h20 与 h23 各 128 局(网格 924), 配对比较。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; LOG=$A/_selfmirror_0925.log
until ! pgrep -f "[g]ate_h23.sh" >/dev/null; do sleep 20; done
TET=$D/ext_tetsutani_demand_preserving_turn_sale_timing.py
for arm in h20:$D/sub_vT7h20_tet.py h23:/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23_tet.py; do nm=${arm%%:*}; pk=${arm#*:}
  OPP=$TET OUT=$A/h2h_${nm}_vs_tet NAME=h2h_${nm}_vs_tet GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $pk 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
done
echo "[$(date +%H:%M:%S)] 自镜像完成" >> $LOG
