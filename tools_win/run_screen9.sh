#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vN13a.py _th15.py,_th25.py,_th40.py --block holdout --seeds 24 --pool public --tag screen9; echo DONE; } > $R/ruler_v2_screen9_0904.log 2>&1
echo ALLDONE > $R/screen9.done
