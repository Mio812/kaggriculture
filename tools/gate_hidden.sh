#!/bin/bash
# 0927 模拟藏牌(Step1009 私有改版 V1 CXD 预算 / V2 提前卖前瞻 / V3 去掉 step738):h44(严格影子)vs h43o(注入对手真实单 = 上限), 各 32 局。
#   差距大 ⇒ 值得做容错影子(对未知近似 Step1009 改版的近似剥削)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_hidden.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%%' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m))))
PYEOF
}
for v in v1 v2 v3; do
  OPP=$D/ext_s1009_hid_$v.py OUT=$A/hid_h44_$v NAME=hid_h44_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7h44_tet.py > /dev/null 2>&1
  summ $A/hid_h44_$v "h44 vs 藏牌$v"
  OPP=$D/ext_s1009_hid_$v.py OUT=$A/hid_h43o_$v NAME=hid_h43o_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 LIMIT=32 $PY intent/oracle_cxd2.py $V/sub_vT7h43o_tet.py > /dev/null 2>&1
  summ $A/hid_h43o_$v "h43o(真实对手单) vs 藏牌$v"
done
OPP=$D/ext_s1009_hid_v1.py GRID_SEED=924 SEED0=4000001 LIMIT=8 NPROC=8 OUT_JSON=$A/_hid_probe_h44.json $PY intent/endgame_route_check.py $V/sub_vT7h44_tet.py 2>&1 | grep "影子" >> $LOG
echo "[$(date +%H:%M:%S)] hidden 完成" >> $LOG
