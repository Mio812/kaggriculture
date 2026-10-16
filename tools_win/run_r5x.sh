#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vF1_r5.py v_r5x.py --block holdout --seeds 24 --pool public --tag r5x; echo DONE; } > $R/ruler_v2_r5x.log 2>&1
echo ALLDONE > $R/r5x.done
