#!/bin/bash
# 0927 前瞻扩展扫描:我方 L87 / L109 / L1211 × 对手 标准 Step1009 / 藏牌 V4(前瞻 8/7)/ 藏牌 V5(10/9), 各 32 局(找「卖太早开始亏价」的边界与能打败我们的设置)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h46scan2.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%%' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m))))
PYEOF
}
for L in L87 L109 L1211; do
  for o in s1009:$D/ext_tetsutani_step1009_0927.py v4:$D/ext_s1009_hid_L87.py v5:$D/ext_s1009_hid_L109.py; do on=${o%%:*}; of=${o#*:}
    OPP=$of OUT=$A/h46${L}_$on NAME=h46${L}_$on GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7h46_${L}_tet.py > /dev/null 2>&1
    summ $A/h46${L}_$on "h46_$L vs $on"
  done
done
echo "[$(date +%H:%M:%S)] h46scan2 完成" >> $LOG
