#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=10 PYTHONIOENCODING=utf-8
{ $PY $RV v_r5x_s4.py v_r5x_op_f20q8.py,v_r5x_op_f30q6.py,v_r5x_op_f20q12.py,v_r5x_op_q8.py --block holdout --seeds 48 --pool public --tag openq; echo DONE; } > $R/ruler_v2_openq.log 2>&1
echo ALLDONE > $R/openq.done
