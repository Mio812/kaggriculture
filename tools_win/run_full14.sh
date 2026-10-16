#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vN12u.py vN14a.py --block both --seeds 48 --pool full --tag vN14a; echo DONE; } > $R/ruler_v2_vN14a.log 2>&1
{ $PY $RV vN13a.py _m1.py,_m2.py --block holdout --seeds 24 --pool public --tag screen10; echo DONE; } > $R/ruler_v2_screen10.log 2>&1
echo ALLDONE > $R/full14.done
