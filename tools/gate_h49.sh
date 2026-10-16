#!/bin/bash
# 0927 h49 验收(预注册见 RUNS.md「h49 验收预注册」):网格 924, 32 局, 与 h48b 同种子配对。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h49.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f 中位 %+.0f | 我方均钱 %.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, sorted(m)[len(m) // 2] if m else 0, st.mean([r['opp_bank'] for r in R]) if R else 0))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
H=$V/sub_vT7h49_tet.py; HB=$V/sub_vT7h48b_tet.py
echo "[$(date +%H:%M:%S)] 开始 h49 md5 $(md5sum $H | cut -c1-8)" >> $LOG
run h48b $HB rep $D/ext_opp16688159_rep.py; run h49 $H rep $D/ext_opp16688159_rep.py; pair $A/h48b_rep $A/h49_rep
for o in s1009:$D/ext_tetsutani_step1009_0927.py ars:$D/ext_arsgorynich_herdsafe_v3_0925.py g4:$D/ext_guru_v4_0926.py tet:$D/ext_tetsutani_dpts_0925old.py v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py v4:$D/ext_s1009_hid_L87.py hL48T20np:$D/ext_s1009_hid_L48T20np.py flex:$D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py hl74:$D/ext_harvest_ledger_v74_0927.py lynn59:$D/ext_lynn_idle_v59_0927.py; do on=${o%%:*}; of=${o#*:}
  run h49 $H $on $of; pair $A/h48b_$on $A/h49_$on; done
echo "[$(date +%H:%M:%S)] h49 对局完成" >> $LOG
cp $H $D/sub_vT7h49_tet.py && $PY tools/precheck.py sub_vT7h49_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h49 完成" >> $LOG
