#!/bin/bash
# 0921 夜链: V50 执行带库 → 活体库重建(含 V50 前三店) → h15c(thomas+V50 变体, 血统优先) → 核心池 + 回归集 → 宽面板/留出尺(h15c)
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis; IDX=/mnt/d/kaggle/data/index
LOG=$AN/_night_chain_0921.log; echo "== start $(date)" >> $LOG
echo "== [1] V50 exec lib $(date)" >> $LOG
PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_ahmed50.py F=2 STEP=216 NPROC=8 $PY intent/build_exec_lib.py >> $AN/_exec_216_v50.log 2>&1; tail -1 $AN/_exec_216_v50.log >> $LOG
PACK=1 PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_ahmed50.py STEP=216 $PY intent/build_exec_lib.py 2>&1 | tail -1 >> $LOG
POOLS="thomas:live_exec_thomas;v50:live_exec_ahmed50,panel_v50_h8,panel_v50_h10;v48:panel_v48_h8" CAP=3 CAP3=2 FROM=216 STEPS=216,288,360 OUT=$IDX/live_opp_lib_v3.json $PY intent/build_live_opp_lib.py 2>&1 | tail -1 >> $LOG
echo "== [2] pack h15c $(date)" >> $LOG
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v7.json $DEV/sub_vT7h15c_tet.py HYBRID=1 HYBRID_SRC=$DEV/ext_thomas2945.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 CORPUS_LIB=$IDX/corpus_lib_0920_d6m.json J1C_COWCAP=12 J1C_STEPS=144,216,288,360 EXEC_LIB=$IDX/exec_lib_216_thomas.json,$IDX/exec_lib_216_ahmed50.json J1C_EXEC=2 LIVE_OPP=$IDX/live_opp_lib_v3.json J1C_LIVEOPP=3 J1C_LIVE_STEPS=216 2>&1 | tail -1 | cut -c1-120 >> $LOG
echo "== [3] core pools + regression h15c $(date)" >> $LOG
for O in thomas v50 lynn2; do tools/chunk_pool.sh $DEV/sub_vT7h15c_tet.py $O 256 4 8 2>&1 | tail -1 >> $LOG; done
PKGS=$DEV/sub_vT7h15c_tet.py NPROC=8 $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-100 >> $LOG
$PY tools/precheck.py $DEV/sub_vT7h15c_tet.py 2>&1 | tail -5 >> $LOG
echo "== [4] wide panel K=4 h15c $(date)" >> $LOG
for O in v43 v45 v46 v48 pipe7 pipe8 k0006 v44y4; do tools/chunk_pool.sh $DEV/sub_vT7h15c_tet.py $O 256 4 8 2>&1 | tail -1 >> $LOG; done
echo "== [5] holdout rulers h15c/h8 $(date)" >> $LOG
for T in h15c h8; do
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_top100 NSEED=1 NPROC=8 MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
  FIX_SHOPS=1 POOL_DIRS=ladder_opp_tapes_elite POOL_FILTER=_s1 NSEED=1 NPROC=8 MAXTASKS=8 $PY intent/ladder_ruler.py $DEV/sub_vT7${T}_tet.py 2>&1 | grep "sub_vT7" | cut -c1-200 >> $LOG
done
echo "== [6] mixed pools re-record (v50_h8 K=4) $(date)" >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h8_tet.py v50 256 4 8 2>&1 | tail -1 >> $LOG
echo "== done $(date)" >> $LOG
