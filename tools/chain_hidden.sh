#!/bin/bash
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h44 完成" $A/_gate_h44.log 2>/dev/null; do sleep 30; done
bash tools/gate_hidden.sh
