#!/bin/bash
# 0927 USER「其他血脉的模型呢, 我们不要遗漏」:本地 13 个开局族里面板未覆盖的 15 个代表(每族最新), h49 与 h50 各 32 局;排在 gate_h50 之后。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_lineages.log
sleep 20; while pgrep -f "tools/gate_h50\.sh" > /dev/null; do sleep 20; done
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -1 | sed "s/^/   /" >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
for o in nihpop:ext_nihilisticneuralnet_kaggriculture_population_robust_economy.py thom13:ext_thomas_v13.py pipe19:ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py \
         nihrace:ext_nihilisticneuralnet_kaggriculture_clone_race_horizon.py ahmed56:ext_ahmed56.py mshock:ext_leo_marketshock_wr1.py tet0926:ext_tetsutani_dpts_0926new.py \
         guru3:ext_guruprasaathas111_kaggriculture_master_engine_v3.py evg31:ext_evgendvorkin_v31_0927.py degu:ext_degnonguidi_kaggriculture_utils_v1.py ahmed53:ext_ahmed53.py \
         k0006:ext_k0006_jaxa.py pipe8:ext_pipe8.py pipe7:ext_pipe7.py ahmed45:ext_ahmed45.py; do
  on=${o%%:*}; of=$D/${o#*:}
  run h49 $V/sub_vT7h49_tet.py $on $of; run h50 $V/sub_vT7h50_tet.py $on $of; pair $A/h49_$on $A/h50_$on
done
echo "[$(date +%H:%M:%S)] lineages 完成" >> $LOG
