#!/bin/bash
# 0927 BIG 档上限探测:整局前瞻(720/719)是否继续压过 48/47(军备竞赛不动点);排在 gate_h47 之后。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h47inf.log
while pgrep -f "tools/gate_h47\.sh" > /dev/null; do sleep 30; done
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
run h47 $V/sub_vT7h47_tet.py hL4847 $D/ext_s1009_hid_L4847.py
run h47 $V/sub_vT7h47_tet.py hLinf $D/ext_s1009_hid_Linf.py
run h47inf $V/sub_vT7h47inf_tet.py s1009 $D/ext_tetsutani_step1009_0927.py
run h47inf $V/sub_vT7h47inf_tet.py hL4847 $D/ext_s1009_hid_L4847.py
run h47inf $V/sub_vT7h47inf_tet.py v5 $D/ext_s1009_hid_L109.py
echo "[$(date +%H:%M:%S)] h47inf 完成" >> $LOG
