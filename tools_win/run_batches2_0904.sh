#!/bin/bash
# 尺子 v2 批次 2(detached): 等批次 1 完成 → DIG 估值 / 晚期包(vN13a 基线 ≡ vN12u)
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=14 PYTHONIOENCODING=utf-8
while [ ! -f $R/ruler_v2_batches0904.done ]; do sleep 60; done
{ $PY $RV vN13a.py _dig60.py,_dig150.py,_late_pkg.py --block both --seeds 48 --pool full --tag dig0904; echo DONE; } > $R/ruler_v2_dig0904.log 2>&1
echo ALLDONE > $R/ruler_v2_batches2_0904.done
