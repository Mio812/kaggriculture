#!/bin/bash
# 0927 USER「实际表现没有 h41c 稳定」:h44 在 1800-2100 段 12/19(中位差 +52), h41c 同段 14/15;输给 h44 的多是 ars / guru v4 型改版。
#   本地复现:h41c / h44 / h47 对「预测族」公开改版(ftf v2 = ars v3 + 10 店对路由改写;haideptry herd-safe sovereign;haideptry 2965 hybrid;leoprovorov song of ice and fire)各 32 局。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_fcpanel.log
sleep 30; while pgrep -f "tools/gate_h48scan\.sh" > /dev/null; do sleep 20; done
summ() { $PY - "$1" "$2" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st, collections
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
ml = collections.Counter('/'.join(x['act'] for x in (r.get('our_mlock') or [])) or 'none' for r in R)
print('== %s: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f 中位 %+.0f | 锁 %s' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0, sorted(m)[len(m) // 2] if m else 0, dict(ml.most_common(3))))
PYEOF
}
run() { OPP=$4 OUT=$A/$1_$3 NAME=$1_$3 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $2 > /dev/null 2>&1; summ $A/$1_$3 "$1 vs $3"; }
pair() { $PY intent/pair_live.py $1 $2 2>&1 | head -2 | sed 's/^/   /' >> $LOG; }
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
for o in ftf2:$D/ext_leoprovorov_ftf_v2_0927.py shep:$D/ext_haideptry_the_shepherds_ledger_herd_safe_sovereign.py hai:$D/ext_haideptry_the_2965_master_hybrid_engine.py song:$D/ext_leoprovorov_a_song_of_ice_and_fire_fixed_flexible.py; do on=${o%%:*}; of=${o#*:}
  for t in h41c h44 h47; do run $t $V/sub_vT7${t}_tet.py $on $of; done
  pair $A/h41c_$on $A/h44_$on; pair $A/h44_$on $A/h47_$on
done
echo "[$(date +%H:%M:%S)] fcpanel 完成" >> $LOG
