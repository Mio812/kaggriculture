#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vF1_r5.py v_r5x_t0.py,vF1_r5_route1.py,v_r5x_r1.py --block holdout --seeds 48 --pool public --tag stack; echo DONE; } > $R/ruler_v2_stack.log 2>&1
echo ALLDONE > $R/stack.done
