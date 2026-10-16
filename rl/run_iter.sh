#!/bin/bash
# RL 策略迭代一轮(0922 夜): 收集(on-policy 分支采样) → 建特征 → 训练(多层 Q/优势) → 导出 → 打包 → 评估
# 用法: BODY=<包> ITER=1 N=240 NPROC=8 bash rl/run_iter.sh
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8
PY=/home/mio/lz/bin/python; DEV=/home/mio/kaggriculture/dev; AN=/mnt/d/kaggle/data/analysis
BODY=${BODY:-$DEV/sub_vT7h17_tet.py}; ITER=${ITER:-1}; N=${N:-240}; NPROC=${NPROC:-8}; OPPS=${OPPS:-v56,v54}
LOG=$AN/_rl_iter${ITER}.log; echo "== iter$ITER start $(date) body=$(basename $BODY) opps=$OPPS N=$N" >> $LOG
BODY=$BODY ITER=$ITER N=$N OPPS=$OPPS TOPN=3 RAND=1 NPROC=$NPROC $PY rl/collect.py >> $LOG 2>&1
tail -1 $LOG
echo "== iter$ITER collect done $(date)" >> $LOG
