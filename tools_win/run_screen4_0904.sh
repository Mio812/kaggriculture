#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
while ! grep -q '^DONE' $R/ruler_v2_screen3_0904.log 2>/dev/null; do sleep 60; done
{ $PY $RV vN13a.py _wave5.py,_wave6.py,_wave6_late.py --block holdout --seeds 24 --pool public --tag screen4; echo DONE; } > $R/ruler_v2_screen4_0904.log 2>&1
