#!/bin/bash
# 0921 夜链 v2: v13 本体的宿主追踪(1,024 条目)→ 执行带库 ×2(陪练 thomas v13 / V53)→ 活体库 v4(thomas 族 / ahmed 族)→ h16c 打包 + 四池 + 回归集 + precheck
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis; IDX=/mnt/d/kaggle/data/index
LOG=$AN/_night_chain_0921b.log; echo "== start $(date)" >> $LOG
while pgrep -f "[d]ay_chain_0921" >/dev/null; do sleep 60; done
echo "== [1] hosts (v13 body vs v13) $(date)" >> $LOG
TRACE_ONLY=1 PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_thomas_v13.py ENTRIES=all F=1 TOPN=0 STEP=216 NPROC=8 LIMIT=1100 $PY intent/book_build.py >> $AN/_hosts_v13.log 2>&1; tail -1 $AN/_hosts_v13.log >> $LOG
echo "== [2] exec lib vs thomas v13 $(date)" >> $LOG
PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_thomas_v13.py F=2 STEP=216 NPROC=8 $PY intent/build_exec_lib.py >> $AN/_exec_216_thomas_v13.log 2>&1; tail -1 $AN/_exec_216_thomas_v13.log >> $LOG
PACK=1 PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_thomas_v13.py STEP=216 $PY intent/build_exec_lib.py 2>&1 | tail -1 | cut -c1-160 >> $LOG
echo "== [3] hosts + exec lib vs V53 $(date)" >> $LOG
TRACE_ONLY=1 PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_ahmed53.py ENTRIES=all F=1 TOPN=0 STEP=216 NPROC=8 LIMIT=1100 $PY intent/book_build.py >> $AN/_hosts_v53.log 2>&1; tail -1 $AN/_hosts_v53.log >> $LOG
PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_ahmed53.py F=2 STEP=216 NPROC=8 $PY intent/build_exec_lib.py >> $AN/_exec_216_ahmed53.log 2>&1; tail -1 $AN/_exec_216_ahmed53.log >> $LOG
PACK=1 PKG=$DEV/sub_vT7h16_tet.py OPP=$DEV/ext_ahmed53.py STEP=216 $PY intent/build_exec_lib.py 2>&1 | tail -1 | cut -c1-160 >> $LOG
echo "== [4] live lib v4 + pack h16c $(date)" >> $LOG
POOLS="thomas:live_exec_thomas_v13,live_exec_thomas;ahmed:live_exec_ahmed53,live_exec_ahmed50" CAP=3 CAP3=2 FROM=216 STEPS=216,288,360 OUT=$IDX/live_opp_lib_v4.json $PY intent/build_live_opp_lib.py 2>&1 | tail -1 >> $LOG
$PY tools/pack_vt7.py $IDX/routes_tetsutani_v7.json $DEV/sub_vT7h16c_tet.py HYBRID=1 HYBRID_SRC=$DEV/ext_thomas_v13.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 CORPUS_LIB=$IDX/corpus_lib_0920_d6m.json J1C_COWCAP=12 J1C_STEPS=144,216,288,360 EXEC_LIB=$IDX/exec_lib_216_thomas_v13.json,$IDX/exec_lib_216_ahmed53.json J1C_EXEC=2 LIVE_OPP=$IDX/live_opp_lib_v4.json J1C_LIVEOPP=3 J1C_LIVE_STEPS=216 2>&1 | tail -1 | cut -c1-120 >> $LOG
echo "== [5] h16c pools + regression + precheck $(date)" >> $LOG
for O in thomas13 v53 thomas v50; do tools/chunk_pool.sh $DEV/sub_vT7h16c_tet.py $O 256 4 8 2>&1 | tail -1 >> $LOG; done
PKGS=$DEV/sub_vT7h16c_tet.py NPROC=8 $PY intent/loss_regression.py 2>&1 | grep "sub_vT7" | cut -c1-100 >> $LOG
$PY tools/precheck.py $DEV/sub_vT7h16c_tet.py 2>&1 | tail -5 >> $LOG
echo "== done $(date)" >> $LOG
