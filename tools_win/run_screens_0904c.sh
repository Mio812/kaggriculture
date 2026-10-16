#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
while [ ! -f $R/screens_0904b.done ]; do sleep 60; done
{ $PY $RV vN13a.py _harv1.py,_full6.py,_full7.py --block holdout --seeds 24 --pool public --tag screen6; echo DONE; } > $R/ruler_v2_screen6_0904.log 2>&1
echo ALLDONE > $R/screens_0904c.done
