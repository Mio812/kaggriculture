#!/bin/bash
# 0927 官方引擎核验(3 局并行, 输出写日志)
cd /mnt/d/kaggle/kaggriculture
LOG=/mnt/d/kaggle/data/analysis/_official_check.log
for a in "424242 0" "424242 1" "777 0" "777 1"; do set -- $a
  (timeout 2400 /home/mio/lz/bin/python intent/official_engine_check.py /home/mio/kaggriculture/dev/sub_vT7h50_tet.py /home/mio/kaggriculture/dev/ext_tetsutani_step1009_0927.py $1 $2 2>&1 | grep "官方引擎" >> $LOG) &
done
wait
echo "[$(date +%H:%M:%S)] 官方引擎核验完成" >> $LOG
