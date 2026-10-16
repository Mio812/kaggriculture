#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vF1_r5.py vF1_r5_route1.py --block both --seeds 48 --pool public --tag route1; echo DONE; } > $R/ruler_v2_route1.log 2>&1
echo ALLDONE > $R/route1.done
