#!/bin/bash
# 0927 h47b(失效钱差符号)检查:①与 h47 在已测对手上逐局相同(s1009 / V4 / ars 各 32);②模拟「第二影子认不出的 ars 变体」(去掉第二影子):
#   h47_nosh2 vs h47b_nosh2 对 ars 各 32 局, 看 h47b 是否避免误切大前瞻。排在 gate_h47 与 gate_h47inf 之后。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h47b.log
sleep 60
while pgrep -f "tools/gate_h47\.sh|tools/gate_h47inf\.sh" > /dev/null; do sleep 30; done
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
lk = collections.Counter('BIG' if any(L[0] > 4 and s < 714 for s, L in (r.get('our_look') or [])) else 'DEF' for r in R)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f | 前瞻档(714 前)%s' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, dict(lk)))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始 h47b md5 $(md5sum $V/sub_vT7h47b_tet.py | cut -c1-8)" >> $LOG
for o in s1009:$D/ext_tetsutani_step1009_0927.py v4:$D/ext_s1009_hid_L87.py ars:$D/ext_arsgorynich_herdsafe_v3_0925.py; do on=${o%%:*}; of=${o#*:}
  run h47b $V/sub_vT7h47b_tet.py $on $of; pair $A/h47_$on $A/h47b_$on; done
run h47nosh2 $V/sub_vT7h47_nosh2_tet.py ars $D/ext_arsgorynich_herdsafe_v3_0925.py; pair $A/h44_ars $A/h47nosh2_ars
run h47bnosh2 $V/sub_vT7h47b_nosh2_tet.py ars $D/ext_arsgorynich_herdsafe_v3_0925.py; pair $A/h44_ars $A/h47bnosh2_ars; pair $A/h47nosh2_ars $A/h47bnosh2_ars
echo "[$(date +%H:%M:%S)] h47b 完成" >> $LOG
