#!/bin/bash
# 0926: 等 h35 闸门结束 → h36 闸门
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h35 完成" $A/_gate_h35.log 2>/dev/null; do sleep 30; done
bash tools/gate_h36.sh
