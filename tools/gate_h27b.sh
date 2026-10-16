#!/bin/bash
# 0926 h27 追加验收(USER「本地测试的数据都是偏高, 提交比预计低好多」⇒ 加两把更接近 2300 层的尺):
#   ① h27 直接对打 h26(网格 924, 128 局):天梯同底盘对手未必是原样拷贝, 表若只会打裸 tetsutani 会在这里露馅;预注册 h27 胜率不显著低于 50%(双侧二项 p ≥ 0.05 或 ≥ 50%)。
#   ② h26 天梯 2200+ 真实对局同种子回归(ladder_56554227 回放, 胜局 + 负局;h26 自身重放 = 噪声底线):报 h26 / h27 的 L→W 与 W→L。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h27.log
until grep -q "h27 闸门完成" $LOG 2>/dev/null; do sleep 30; done
OPP=$D/sub_vT7h26_tet.py OUT=$A/h2h_h27_vs_h26 NAME=h2h_h27_vs_h26 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h27_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
PKGS=$D/sub_vT7h26_tet.py,$V/sub_vT7h27_tet.py SUBS=56554227 NPROC=8 $PY intent/loss_regression.py 2>&1 | tail -3 | cut -c1-260 >> $LOG
echo "[$(date +%H:%M:%S)] h27 追加验收完成" >> $LOG
