#!/bin/bash
# h14 多方验证批 v2(0920 晚): ⚠ K=2 与 K=4 作业的 (seed→店序) 不同, 配对必须同 K —— 与 h7 的 K=4 池配 K=4, 与 K=2 池配 K=2;并重录两个混池(lynn2_h14 / v50_h8)
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
NP=${NP:-8}; LOG=$AN/_validate_h14.log; echo "== start v2 $(date) NP=$NP" >> $LOG
echo "== [0] re-record mixed pools at K=4 $(date)" >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h14_tet.py lynn2 256 4 $NP 2>&1 | tail -1 >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h8_tet.py v50 256 4 $NP 2>&1 | tail -1 >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h12_tet.py v50 256 4 $NP 2>&1 | tail -1 >> $LOG
echo "== [1] wide panel K=4 (paired with h7/h8 K=4 pools) $(date)" >> $LOG
for O in v43 v45 v46 v48 pipe7 pipe8 k0006 v44y4; do tools/chunk_pool.sh $DEV/sub_vT7h14_tet.py $O 256 4 $NP 2>&1 | tail -1 >> $LOG; done
echo "== [2] wide panel K=2 (paired with h7 K=2 pools) $(date)" >> $LOG
for O in tetsu hfx j1cp t6b h3b8 pipe4 v47 v44 adv6; do tools/chunk_pool.sh $DEV/sub_vT7h14_tet.py $O 128 2 $NP 2>&1 | tail -1 >> $LOG; done
echo "== [3] real-tape holdout rulers $(date)" >> $LOG
for T in h14 h8; do
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_top100 NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_elite POOL_FILTER=_s1 NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
done
FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_mine,ladder_opp_tapes_high NSEED=1 NPROC=$NP MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7h14_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
echo "== [4] h14g (D6MIN=5) regression + thomas 256 $(date)" >> $LOG
PKGS=$DEV/sub_vT7h14g_tet.py NPROC=$NP $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-120 >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h14g_tet.py thomas 256 4 $NP 2>&1 | tail -1 >> $LOG
echo "== done v2 $(date)" >> $LOG
