#!/bin/bash
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=12 PYTHONIOENCODING=utf-8
{ $PY $RV v_pk58.py v_pk58x.py --block holdout --seeds 24 --pool public --tag portpk; echo DONE; } > $R/ruler_v2_portpk.log 2>&1
{ $PY $RV v_ik.py v_ikx.py --block holdout --seeds 24 --pool public --tag portik; echo DONE; } > $R/ruler_v2_portik.log 2>&1
{ $PY $RV v_hfx.py v_hfxx.py --block holdout --seeds 24 --pool public --tag porthfx; echo DONE; } > $R/ruler_v2_porthfx.log 2>&1
echo ALLDONE > $R/port.done
