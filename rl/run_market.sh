#!/bin/bash
# 市场层 RL 训练一轮(0923): 采样(一步反事实) → 拟合 Q/优势 → 贪心策略 → 同局配对评估
cd /mnt/d/kaggle/kaggriculture; export PYTHONIOENCODING=utf-8
PY=/home/mio/lz/bin/python; AN=/mnt/d/kaggle/data/analysis; LOG=$AN/_rl_market.log
N=${N:-200}; K=${K:-4}; NPROC=${NPROC:-12}; BUDGET=${BUDGET:-1.0}
echo "== 采样 start $(date) N=$N K=$K" >> $LOG
N=$N K=$K NPROC=$NPROC BUDGET=$BUDGET $PY rl/market_env.py >> $LOG 2>&1
tail -3 $LOG
