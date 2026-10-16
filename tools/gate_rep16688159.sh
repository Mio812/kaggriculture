#!/bin/bash
# 0927 仿 16688159(固定开局带 + 旧 tetsutani):h41c / h47 / 裸 Step1009 各 32 局;排在 h48b 验收之后。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_rep.log
sleep 20; while pgrep -f "tools/gate_h48b\.sh" > /dev/null; do sleep 20; done
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
ml = collections.Counter('/'.join(x['act'] for x in (r.get('our_mlock') or [])) or 'none' for r in R)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f 中位 %+.0f 最差 %+.0f | 我方均钱 %.0f | 锁 %s' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, sorted(m)[len(m) // 2] if m else 0, min(m) if m else 0, st.mean([r['opp_bank'] for r in R]) if R else 0, dict(ml.most_common(3))))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
run h41c $V/sub_vT7h41c_tet.py rep $D/ext_opp16688159_rep.py
run h47 $V/sub_vT7h47_tet.py rep $D/ext_opp16688159_rep.py
run s1009 $D/ext_tetsutani_step1009_0927.py rep $D/ext_opp16688159_rep.py
run tetold $D/ext_tetsutani_dpts_0925old.py rep $D/ext_opp16688159_rep.py
echo "[$(date +%H:%M:%S)] rep 完成" >> $LOG
