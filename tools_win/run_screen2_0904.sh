#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
while ! grep -q '^DONE' $R/ruler_v2_screen1_0904.log 2>/dev/null; do sleep 60; done
{ $PY $RV vN13a.py _late3.py --block holdout --seeds 24 --pool public --tag screen2; echo DONE; } > $R/ruler_v2_screen2_0904.log 2>&1
