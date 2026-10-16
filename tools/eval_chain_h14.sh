#!/bin/bash
# h14 验收链(0920): 等 V50/lynn2 面板 → 回归集 → elite _s0 → 镜像 vs h8 → precheck → V50 book(同 243 条目)构建
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
LOG=$AN/_eval_chain_h14.log; echo "== start $(date)" >> $LOG
while pgrep -f "[r]ecord_live_pool" >/dev/null; do sleep 30; done
echo "== [1] regression $(date)" >> $LOG
PKGS=$DEV/sub_vT7h14_tet.py NPROC=8 $PY intent/loss_regression.py >> $LOG 2>&1
echo "== [2] elite _s0 $(date)" >> $LOG
FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_elite POOL_FILTER=_s0 NSEED=1 NPROC=8 MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7h14_tet.py 2>&1 | head -4 | cut -c1-300 >> $LOG
echo "== [3] mirror vs h8 $(date)" >> $LOG
OPP=$DEV/sub_vT7h8_tet.py OUT=$AN/panel_h8_h14 NAME=panel_h8_h14 K=2 NPROC=4 MAXTASKS=4 $PY intent/record_live_pool.py $DEV/sub_vT7h14_tet.py 2>&1 | tail -2 >> $LOG
echo "== [4] precheck $(date)" >> $LOG
$PY tools/precheck.py $DEV/sub_vT7h14_tet.py 2>&1 | tail -6 >> $LOG
echo "== [5] V50 book build $(date)" >> $LOG
PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_ahmed50.py ENTRIES=pool:$AN/panel_v50_h10 F=2 TOPN=4 STEP=216 NPROC=8 LIMIT=400 $PY intent/book_build.py >> $AN/_book_v50_build.log 2>&1
tail -1 $AN/_book_v50_build.log >> $LOG
echo "== done $(date)" >> $LOG
