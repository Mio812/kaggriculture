#!/bin/bash
# 0927 提前卖前瞻扫描(镜像局抢卖军备竞赛;藏牌 V2 = Step1009 前瞻 6/5 → h44 只 42.2%、知道其卖单也 46.9%):
#   h46_L54 / L65 / L87(= h44 + 我方 _S738_LOOK/_S809_LOOK)各对 裸 Step1009 / 藏牌 V2 32 局。基线 h44(同网格前 32 局)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h46scan.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]; R = [r for r in R if int(r['ep'].split('_')[-1]) < 32] if R and '_' in R[0]['ep'] else R
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%%' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m))))
PYEOF
}
summ $A/h44_s1009 "基线 h44 vs Step1009(前 32)"
summ $A/hid_h44_v2 "基线 h44 vs 藏牌V2"
for L in L54 L65 L87; do
  for o in s1009:$D/ext_tetsutani_step1009_0927.py v2:$D/ext_s1009_hid_v2.py; do on=${o%%:*}; of=${o#*:}
    OPP=$of OUT=$A/h46${L}_$on NAME=h46${L}_$on GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7h46_${L}_tet.py > /dev/null 2>&1
    summ $A/h46${L}_$on "h46_$L vs $on"
  done
done
echo "[$(date +%H:%M:%S)] h46scan 完成" >> $LOG
