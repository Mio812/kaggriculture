#!/bin/bash
# 0927 h43 = h41c 去掉「影子失效即解锁」(md5 307bb8f0;裸 Step1009 对 ars 84.4% vs h41c 71.9%)· h43o = h43 + 测试装置注入对手真实单(多版本影子上限)。各 64 局(得分口径)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h43.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%%' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m))))
PYEOF
}
OPP=$D/ext_arsgorynich_herdsafe_v3_0925.py OUT=$A/h43_ars NAME=h43_ars GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7h43_tet.py > /dev/null 2>&1
summ $A/h43_ars "h43 vs ars"
for o in ars:$D/ext_arsgorynich_herdsafe_v3_0925.py g4:$D/ext_guru_v4_0926.py tet:$D/ext_tetsutani_dpts_0925old.py; do on=${o%%:*}; of=${o#*:}
  OPP=$of OUT=$A/h43o_$on NAME=h43o_$on GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 LIMIT=64 $PY intent/oracle_cxd2.py $V/sub_vT7h43o_tet.py > /dev/null 2>&1
  summ $A/h43o_$on "h43o(真实对手单) vs $on"
done
echo "[$(date +%H:%M:%S)] h43 完成" >> $LOG
