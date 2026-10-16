#!/bin/bash
# 0921 日链: 等 V50 执行带库 → 打包 → 新前沿量尺(thomas v13 / V53)→ h16(v13 底盘)/h16b(+执行带活体)/h15c → 回归集
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis; IDX=/mnt/d/kaggle/data/index
LOG=$AN/_day_chain_0921.log; echo "== start $(date)" >> $LOG
while pgrep -f "[b]uild_exec_lib" >/dev/null; do sleep 30; done
echo "== [1] pack V50 exec + live v3 $(date)" >> $LOG
PACK=1 PKG=$DEV/sub_vT7h12_tet.py OPP=$DEV/ext_ahmed50.py STEP=216 $PY intent/build_exec_lib.py 2>&1 | tail -1 | cut -c1-160 >> $LOG
POOLS="thomas:live_exec_thomas;v50:live_exec_ahmed50,panel_v50_h8,panel_v50_h10;v48:panel_v48_h8" CAP=3 CAP3=2 FROM=216 STEPS=216,288,360 OUT=$IDX/live_opp_lib_v3.json $PY intent/build_live_opp_lib.py 2>&1 | tail -1 >> $LOG
echo "== [2] new frontier rulers $(date)" >> $LOG
for P in v53:thomas13 v53:v50 thomas13:v50; do A=${P%%:*}; B=${P##*:}; case $A in v53) AF=$DEV/ext_ahmed53.py;; thomas13) AF=$DEV/ext_thomas_v13.py;; esac; tools/chunk_pool.sh $AF $B 128 2 8 2>&1 | tail -1 >> $LOG; done
for T in h8 h15b h16; do tools/chunk_pool.sh $DEV/sub_vT7${T}_tet.py thomas13 256 4 8 2>&1 | tail -1 >> $LOG; done
tools/chunk_pool.sh $DEV/sub_vT7h16_tet.py thomas 256 4 8 2>&1 | tail -1 >> $LOG
tools/chunk_pool.sh $DEV/sub_vT7h16_tet.py v50 256 4 8 2>&1 | tail -1 >> $LOG
echo "== [3] pack h16b / h15c $(date)" >> $LOG
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v7.json $DEV/sub_vT7h16b_tet.py HYBRID=1 HYBRID_SRC=$DEV/ext_thomas_v13.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 CORPUS_LIB=$IDX/corpus_lib_0920_d6m.json J1C_COWCAP=12 J1C_STEPS=144,216,288,360 EXEC_LIB=$IDX/exec_lib_216_thomas.json,$IDX/exec_lib_216_ahmed50.json J1C_EXEC=2 LIVE_OPP=$IDX/live_opp_lib_v3.json J1C_LIVEOPP=3 J1C_LIVE_STEPS=216 2>&1 | tail -1 | cut -c1-120 >> $LOG
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v7.json $DEV/sub_vT7h15c_tet.py HYBRID=1 HYBRID_SRC=$DEV/ext_thomas2945.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 CORPUS_LIB=$IDX/corpus_lib_0920_d6m.json J1C_COWCAP=12 J1C_STEPS=144,216,288,360 EXEC_LIB=$IDX/exec_lib_216_thomas.json,$IDX/exec_lib_216_ahmed50.json J1C_EXEC=2 LIVE_OPP=$IDX/live_opp_lib_v3.json J1C_LIVEOPP=3 J1C_LIVE_STEPS=216 2>&1 | tail -1 | cut -c1-120 >> $LOG
echo "== [4] h16b / h15c pools $(date)" >> $LOG
for O in thomas13 v53 thomas v50; do tools/chunk_pool.sh $DEV/sub_vT7h16b_tet.py $O 256 4 8 2>&1 | tail -1 >> $LOG; done
for O in thomas13 v53; do tools/chunk_pool.sh $DEV/sub_vT7h15c_tet.py $O 256 4 8 2>&1 | tail -1 >> $LOG; done
echo "== [5] regression h16 h16b h15c $(date)" >> $LOG
PKGS=$DEV/sub_vT7h16_tet.py,$DEV/sub_vT7h16b_tet.py,$DEV/sub_vT7h15c_tet.py NPROC=8 $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-100 >> $LOG
$PY tools/precheck.py $DEV/sub_vT7h16b_tet.py 2>&1 | tail -5 >> $LOG
echo "== done $(date)" >> $LOG
