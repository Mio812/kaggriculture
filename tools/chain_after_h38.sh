#!/bin/bash
# 0926: 等 h38 闸门(含 vs h35 配对)结束 → h39 网格 924 直接验证 → h35c 伤害检查
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h38 vs h35 配对完成" $A/_gate_h38.log 2>/dev/null; do sleep 30; done
bash tools/gate_h39.sh
bash tools/gate_h35c.sh
