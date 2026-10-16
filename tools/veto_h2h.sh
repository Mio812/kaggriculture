#!/bin/bash
# 0926 否决项: 候选 vs h26(在役, 判断型会换带)直接对打, 网格 924 前 64 局;与 h28 vs h26 逐局配对。
#   预注册: 候选 vs h26 胜局数 不低于 h28 vs h26 的配对 z > −1.96(不伤);另跑 h26 真实 2200+ 局回归(20 局, 冻结对手)。
#   用法: bash tools/veto_h2h.sh <候选标签, 如 h35>   (包 = dev_variants/sub_vT7<标签>_tet.py)
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_veto_h2h.log; H26=$V/sub_vT7h26_tet.py
for v in h28 "$1"; do
  OPP=$H26 OUT=$A/h2h26_g924_$v NAME=h2h26_g924_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7${v}_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
done
$PY intent/pair_live.py $A/h2h26_g924_h28 $A/h2h26_g924_$1 2>&1 | head -1 >> $LOG
PKGS=$V/sub_vT7$1_tet.py SUBS=56554227 NPROC=8 $PY intent/loss_regression.py 2>&1 | tail -4 >> $LOG
echo "[$(date +%H:%M:%S)] veto $1 完成" >> $LOG
