#!/bin/bash
# 0928 h51t3(收官番茄 v3)验收:17 对手 × 32 局与 h50 配对 + 对打 h50;预注册见 RUNS.md。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h51t3.log
run() { OPP=$3 OUT=$A/$1_$2 NAME=$1_$2 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7$1_tet.py > /dev/null 2>&1; }
pair() { $PY intent/pair_live.py $A/h50_$1 $A/h51t3_$1 2>&1 | head -1 | sed "s/^/[$1] /" >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始 h51t3 md5 $(md5sum $V/sub_vT7h51t3_tet.py | cut -c1-8)" >> $LOG
for o in s1009:ext_tetsutani_step1009_0927.py ars:ext_arsgorynich_herdsafe_v3_0925.py g4:ext_guru_v4_0926.py tet:ext_tetsutani_dpts_0925old.py v57:ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py \
         flex:ext_flexonafft_kaggriculture_multi_route_farming_agent.py hl74:ext_harvest_ledger_v74_0927.py pipe19:ext_nathanjacob_kaggriculture_pipe19_sale_advance_overflow.py thom13:ext_thomas_v13.py \
         nihpop:ext_nihilisticneuralnet_kaggriculture_population_robust_economy.py ahmed53:ext_ahmed53.py tet0926:ext_tetsutani_dpts_0926new.py guru3:ext_guruprasaathas111_kaggriculture_master_engine_v3.py \
         song0928:ext_song_0928.py shep0928:ext_haideptry_the_shepherds_ledger_herd_safe_sovereign.py g4n:ext_guru_v4_0928.py rep:ext_opp16688159_rep.py; do
  on=${o%%:*}; of=$D/${o#*:}
  [ -d $A/h50_$on ] && [ $(ls $A/h50_$on | wc -l) -ge 32 ] || run h50 $on $of
  run h51t3 $on $of; pair $on
done
OPP=$V/sub_vT7h50_tet.py OUT=$A/h51t3_vs_h50 NAME=h51t3_vs_h50 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7h51t3_tet.py > /dev/null 2>&1
$PY - $A/h51t3_vs_h50 >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
R = [json.load(open(f)) for f in glob.glob(sys.argv[1] + '/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== h51t3 对打 h50: %d 局 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f' % (len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0))
PYEOF
echo "[$(date +%H:%M:%S)] h51t3 对局完成" >> $LOG
cp $V/sub_vT7h51t3_tet.py $D/sub_vT7h51t3_tet.py && $PY tools/precheck.py sub_vT7h51t3_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h51t3 完成" >> $LOG
