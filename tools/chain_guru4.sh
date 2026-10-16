#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h40 完成" $A/_gate_h40.log 2>/dev/null; do sleep 30; done
bash tools/gate_guru4.sh
bash tools/gate_newlead.sh
