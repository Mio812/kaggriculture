#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h37 完成" $A/_gate_h37.log 2>/dev/null; do sleep 30; done
bash tools/gate_h35c.sh
