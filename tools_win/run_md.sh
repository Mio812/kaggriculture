#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=6 PYTHONIOENCODING=utf-8
{ $PY $RV vN15a.py _md1.py --block holdout --seeds 24 --pool full --tag mdump; echo DONE; } > $R/ruler_v2_mdump.log 2>&1
echo ALLDONE > $R/mdump.done
