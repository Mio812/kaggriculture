#!/bin/bash
# 0927 h46 成本筛(预注册见 RUNS.md「0927 下午 提前卖前瞻军备竞赛」):大前瞻对非镜像对手是否压价亏钱;各 32 局, 网格 924, 与 h44 同种子配对。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h46cost.log
while pgrep -f "gate_h46scan2" > /dev/null; do sleep 30; done
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f · 我方均钱 %.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, st.mean([r['opp_bank'] for r in R]) if R else 0))
PYEOF
}
run() {  # $1 包名(h44 / h46L4847 …) $2 包文件 $3 对手标签 $4 对手文件
  OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1
  summ $A/$1_$3 "$1 vs $3"
}
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
OLD="ars:$D/ext_arsgorynich_herdsafe_v3_0925.py g4:$D/ext_guru_v4_0926.py tet:$D/ext_tetsutani_dpts_0925old.py v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py"
NEW="lynn59:$D/ext_lynn_idle_v59_0927.py lynn58:$D/ext_lynn_wheat_v58_0927.py flex:$D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py hl74:$D/ext_harvest_ledger_v74_0927.py"
declare -A BASE=([ars]=h44_ars [g4]=h44_g4 [tet]=h44_tet [v57]=h44_v57)
# 1) 极端档 L4847:老对手成本 + 镜像收益
for o in $OLD; do on=${o%%:*}; of=${o#*:}; run h46L4847 $V/sub_vT7h46_L4847_tet.py $on $of; pair $A/${BASE[$on]} $A/h46L4847_$on; done
run h46L4847 $V/sub_vT7h46_L4847_tet.py s1009 $D/ext_tetsutani_step1009_0927.py; pair $A/h44_s1009 $A/h46L4847_s1009
run h46L4847 $V/sub_vT7h46_L4847_tet.py v5 $D/ext_s1009_hid_L109.py
# 2) 新公开 4 个:h44 基线 + L4847
for o in $NEW; do on=${o%%:*}; of=${o#*:}; run h44 $V/sub_vT7h44_tet.py $on $of; run h46L4847 $V/sub_vT7h46_L4847_tet.py $on $of; pair $A/h44_$on $A/h46L4847_$on; done
# 3) 中间档 L2423 / L1211:老对手成本
for L in L2423 L1211; do
  for o in $OLD; do on=${o%%:*}; of=${o#*:}; run h46$L $V/sub_vT7h46_${L}_tet.py $on $of; pair $A/${BASE[$on]} $A/h46${L}_$on; done
done
run h46L2423 $V/sub_vT7h46_L2423_tet.py s1009 $D/ext_tetsutani_step1009_0927.py; run h46L2423 $V/sub_vT7h46_L2423_tet.py v5 $D/ext_s1009_hid_L109.py
echo "[$(date +%H:%M:%S)] h46cost 完成" >> $LOG
