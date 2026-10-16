#!/bin/bash
# 0927 h48 扫描:大前瞻档扩成三件套(前瞻 48/47 + s809 门槛 + 去保护)。h48a = 门槛 20, h48b = 门槛 2;各 32 局, 网格 924。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h48scan.log
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
lk = collections.Counter('BIG' if any(L[0] > 4 and s < 714 for s, L in (r.get('our_look') or [])) else 'DEF' for r in R)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f | 前瞻档 %s' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, dict(lk)))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
run h47 $V/sub_vT7h47_tet.py hL48T2np $D/ext_s1009_hid_L48T2np.py
for t in h48a h48b; do
  for o in hL48T20np:$D/ext_s1009_hid_L48T20np.py hL48T2np:$D/ext_s1009_hid_L48T2np.py s1009:$D/ext_tetsutani_step1009_0927.py v5:$D/ext_s1009_hid_L109.py hL4847:$D/ext_s1009_hid_L4847.py ars:$D/ext_arsgorynich_herdsafe_v3_0925.py; do on=${o%%:*}; of=${o#*:}
    run $t $V/sub_vT7${t}_tet.py $on $of; pair $A/h47_$on $A/${t}_$on; done
done
echo "[$(date +%H:%M:%S)] h48scan 完成" >> $LOG
