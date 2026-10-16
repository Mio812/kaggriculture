#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=14 PYTHONIOENCODING=utf-8
while [ ! -f $R/ruler_v2_batches4_0904.done ]; do sleep 60; done
{ $PY $RV vN13a.py _fb3.py,_fb3_db5.py,_fb6_db5.py --block both --seeds 48 --pool full --tag feed0904; echo DONE; } > $R/ruler_v2_feed0904.log 2>&1
echo ALLDONE > $R/ruler_v2_batches5_0904.done
