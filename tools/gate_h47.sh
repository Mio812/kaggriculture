#!/bin/bash
# 0927 h47 验收(预注册见 RUNS.md「0927 下午」h47 条):网格 924, 与 h44 同种子配对。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h47.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
lk = collections.Counter(('BIG@%d' % [s for s, L in r['our_look'] if L[0] > 4][0]) if any(L[0] > 4 for s, L in (r.get('our_look') or [])) else 'DEF' for r in R)
lk = collections.Counter('BIG' if x.startswith('BIG') else x for x in lk.elements())
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f | 前瞻档 %s' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, dict(lk)))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=$5 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
H47=$V/sub_vT7h47_tet.py; H44=$V/sub_vT7h44_tet.py
echo "[$(date +%H:%M:%S)] 开始 h47 md5 $(md5sum $H47 | cut -c1-8)" >> $LOG
run h47 $H47 s1009 $D/ext_tetsutani_step1009_0927.py 64; pair $A/h44_s1009 $A/h47_s1009
for o in v2:$D/ext_s1009_hid_v2.py v4:$D/ext_s1009_hid_L87.py v5:$D/ext_s1009_hid_L109.py; do on=${o%%:*}; of=${o#*:}
  run h44 $H44 $on $of 32; run h47 $H47 $on $of 32; pair $A/h44_$on $A/h47_$on; done
for o in ars:$D/ext_arsgorynich_herdsafe_v3_0925.py g4:$D/ext_guru_v4_0926.py tet:$D/ext_tetsutani_dpts_0925old.py v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; do on=${o%%:*}; of=${o#*:}
  run h47 $H47 $on $of 64; pair $A/h44_$on $A/h47_$on; done
for o in lynn59:$D/ext_lynn_idle_v59_0927.py lynn58:$D/ext_lynn_wheat_v58_0927.py flex:$D/ext_flexonafft_kaggriculture_multi_route_farming_agent.py hl74:$D/ext_harvest_ledger_v74_0927.py; do on=${o%%:*}; of=${o#*:}
  run h44 $H44 $on $of 32; run h47 $H47 $on $of 32; pair $A/h44_$on $A/h47_$on; done
echo "[$(date +%H:%M:%S)] h47 对局完成" >> $LOG
cp $H47 $D/sub_vT7h47_tet.py && $PY tools/precheck.py sub_vT7h47_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h47 完成" >> $LOG
