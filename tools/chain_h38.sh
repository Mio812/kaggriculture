#!/bin/bash
# 0926: 等 h37 闸门结束 → h38(组合)闸门 → h35c 伤害检查
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h37 完成" $A/_gate_h37.log 2>/dev/null; do sleep 30; done
bash tools/gate_h38.sh
bash tools/gate_h35c.sh
