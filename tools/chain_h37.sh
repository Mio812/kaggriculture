#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h36 完成" $A/_gate_h36.log 2>/dev/null; do sleep 30; done
bash tools/gate_h37.sh
