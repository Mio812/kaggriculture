#!/bin/bash
# 尺子 v2 批次串行(detached, 不随 Claude 进程死): 奶册 → 经济包 → 莓册+晚麦
cd /home/mio/kaggriculture/tools
R=/mnt/d/kaggle/data/reports; PY=/home/mio/lz/bin/python; RV=/mnt/d/kaggle/kaggriculture/tools_win/ruler_v2.py
export RV2_PROCS=14 PYTHONIOENCODING=utf-8
{ $PY $RV vN12u.py _ohk0.py,_ohk05.py,_ohf6.py,_ohk0_f6.py --block both --seeds 48 --pool full --tag herd0904; echo DONE; } > $R/ruler_v2_herd0904.log 2>&1
{ $PY $RV vN12u.py _sell6.py,_sell24.py,_goose0.py,_dropk05.py,_pkgF1.py --block both --seeds 48 --pool full --tag econ0904; echo DONE; } > $R/ruler_v2_econ0904.log 2>&1
{ $PY $RV vN12u.py _fres10.py,_fres20.py,_lw30.py --block both --seeds 48 --pool full --tag fres_lw0904; echo DONE; } > $R/ruler_v2_fres_lw0904.log 2>&1
echo ALLDONE > $R/ruler_v2_batches0904.done
