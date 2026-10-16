#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=14 PYTHONIOENCODING=utf-8
while [ ! -f $R/ruler_v2_batches3_0904.done ]; do sleep 60; done
{ $PY $RV vN13a.py _dropeve22.py,_db5_eve22.py --block both --seeds 48 --pool full --tag logi0904; echo DONE; } > $R/ruler_v2_logi0904.log 2>&1
echo ALLDONE > $R/ruler_v2_batches4_0904.done
