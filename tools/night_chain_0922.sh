#!/bin/bash
# 0922 夜链(RL 数据扩充, USER「RL 还需继续深究」): 用现役本体 h17 对当前人群陪练 {V56, V54} 生成决策样本(book_build 型: 基线 + top-4 × F=2 未来, 同组 5 候选),
#   216 层(池内条目 243)+ 288 层(前四店条目)+ 360 层(前五店条目, 只 V56)⇒ 明早重建 valdata 特征 + 重训(含 288/360 层模型)
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8; PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
LOG=$AN/_night_chain_0922.log; echo "== start $(date)" >> $LOG
while pgrep -f "[c]hunk_pool.sh|[r]ecord_live_pool|[l]oss_regression" >/dev/null; do sleep 60; done
echo "== [1] 216 层 h17 vs V56 (pool entries) $(date)" >> $LOG
PKG=$DEV/sub_vT7h17_tet.py OPP=$DEV/ext_ahmed56.py ENTRIES=pool:$AN/panel_v56_h17 F=2 TOPN=4 STEP=216 NPROC=8 LIMIT=400 $PY intent/book_build.py >> $AN/_book_h17_v56.log 2>&1; tail -1 $AN/_book_h17_v56.log >> $LOG
echo "== [2] 216 层 h17 vs V54 $(date)" >> $LOG
PKG=$DEV/sub_vT7h17_tet.py OPP=$DEV/ext_ahmed54.py ENTRIES=pool:$AN/panel_v54_h17 F=2 TOPN=4 STEP=216 NPROC=8 LIMIT=400 $PY intent/book_build.py >> $AN/_book_h17_v54.log 2>&1; tail -1 $AN/_book_h17_v54.log >> $LOG
echo "== [3] 288 层 h17 vs V56 $(date)" >> $LOG
PKG=$DEV/sub_vT7h17_tet.py OPP=$DEV/ext_ahmed56.py ENTRIES=pool:$AN/panel_v56_h17 F=2 TOPN=4 STEP=288 NPROC=8 LIMIT=400 $PY intent/book_build.py >> $AN/_book_h17_v56_s288.log 2>&1; tail -1 $AN/_book_h17_v56_s288.log >> $LOG
echo "== [4] 360 层 h17 vs V56 $(date)" >> $LOG
PKG=$DEV/sub_vT7h17_tet.py OPP=$DEV/ext_ahmed56.py ENTRIES=pool:$AN/panel_v56_h17 F=2 TOPN=4 STEP=360 NPROC=8 LIMIT=400 $PY intent/book_build.py >> $AN/_book_h17_v56_s360.log 2>&1; tail -1 $AN/_book_h17_v56_s360.log >> $LOG
echo "== done $(date)" >> $LOG
