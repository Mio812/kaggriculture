#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
while [ ! -f $R/screens_final.done ]; do sleep 30; done
{ $PY $RV vN12u.py vF1_r5.py,v_pk58.py,v_ik.py --block both --seeds 48 --pool full --tag r5base; echo DONE; } > $R/ruler_v2_r5base.log 2>&1
echo ALLDONE > $R/r5base.done
