#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vN13a.py _late2.py,_exec2.py,_late2_exec2.py --block holdout --seeds 24 --pool public --tag screen1; echo DONE; } > $R/ruler_v2_screen1_0904.log 2>&1
