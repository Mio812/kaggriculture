#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV vN13a.py _cand_c.py,_cand_e.py,_cand_d.py --block holdout --seeds 24 --pool public --tag screen8; echo DONE; } > $R/ruler_v2_screen8_0904.log 2>&1
{ $PY $RV vN13a.py _cand_a.py,_cand_b.py,_kwauto.py --block holdout --seeds 24 --pool public --tag screen7; echo DONE; } > $R/ruler_v2_screen7_0904.log 2>&1
echo ALLDONE > $R/screens_final.done
