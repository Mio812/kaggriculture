#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "guru4 完成" $A/_gate_guru4.log 2>/dev/null; do sleep 30; done
bash tools/gate_chassis_rr.sh
