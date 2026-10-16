#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vF1_r5.py v_sdx_c85.py,v_sdx_c70.py --block holdout --seeds 24 --pool public --tag sdx; echo DONE; } > $R/ruler_v2_sdx.log 2>&1
echo ALLDONE > $R/sdx.done
