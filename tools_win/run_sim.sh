#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vF1_r5.py v_r5x_t0.py,v_r5x_s4.py,v_r5x_s8.py,v_r5x_s16.py --block holdout --seeds 48 --pool public --tag simgate; echo DONE; } > $R/ruler_v2_simgate.log 2>&1
echo ALLDONE > $R/simgate.done
