#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h41b 完成" $A/_gate_h41b.log 2>/dev/null; do sleep 30; done
bash tools/gate_h41c.sh
