#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=14 PYTHONIOENCODING=utf-8
while [ ! -f $R/ruler_v2_batches2_0904.done ]; do sleep 60; done
{ $PY $RV vN13a.py _db2.py,_db5.py,_exec1.py --block both --seeds 48 --pool full --tag exec0904; echo DONE; } > $R/ruler_v2_exec0904.log 2>&1
echo ALLDONE > $R/ruler_v2_batches3_0904.done
