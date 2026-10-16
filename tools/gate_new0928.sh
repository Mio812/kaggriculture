#!/bin/bash
# 0928 日报更新的公开版(09-27 更新):h49 / h50 各 32 局 + 攻击生效检查(16 局)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_new0928.log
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
for o in hai0928:ext_haideptry_the_2965_master_hybrid_engine.py leo2965:ext_leoprovorov_2965_master_engine.py shep0928:ext_haideptry_the_shepherds_ledger_herd_safe_sovereign.py lynn0928:ext_lynn_idle_0928.py song0928:ext_song_0928.py g4n:ext_guru_v4_0928.py hln:ext_harvest_ledger_0928.py; do
  on=${o%%:*}; of=$D/${o#*:}
  echo "-- $on 攻击检查:" >> $LOG; LIMIT=16 NPROC=8 $PY intent/attack_effect_scan.py $V/sub_vT7h50_tet.py $of 2>&1 | grep -v HP_TELE | sed 's/^/   /' >> $LOG
  run h49 $V/sub_vT7h49_tet.py $on $of; run h50 $V/sub_vT7h50_tet.py $on $of; pair $A/h49_$on $A/h50_$on
done
echo "[$(date +%H:%M:%S)] new0928 完成" >> $LOG
