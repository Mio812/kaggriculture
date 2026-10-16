#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vN12u.py v_eco.py --block holdout --seeds 24 --pool public --tag eco; echo DONE; } > $R/ruler_v2_eco.log 2>&1
