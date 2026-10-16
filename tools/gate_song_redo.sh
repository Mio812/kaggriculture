#!/bin/bash
# 0928 song(MarketShock-M1-WR1K)入口修正后重跑:等 gate_new0928 结束, 删掉入口错误期间的结果, 重跑攻击检查 + h49/h50 各 32 局。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_new0928.log
sleep 20; while pgrep -f "tools/gate_new0928\.sh" > /dev/null; do sleep 20; done
rm -rf $A/h49_song0928 $A/h50_song0928
echo "-- song0928(入口修正后重跑)攻击检查:" >> $LOG
LIMIT=16 NPROC=8 $PY intent/attack_effect_scan.py $V/sub_vT7h50_tet.py $D/ext_song_0928.py 2>&1 | grep -v HP_TELE | sed 's/^/   /' >> $LOG
for t in h49 h50; do
  OPP=$D/ext_song_0928.py OUT=$A/${t}_song0928 NAME=${t}_song0928 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7${t}_tet.py > /dev/null 2>&1
  $PY - $A/${t}_song0928 "$t vs song0928(修正)" >> $LOG 2>&1 <<'PYEOF'
import json, glob, sys, statistics as st
d, lab = sys.argv[1], sys.argv[2]; R = [json.load(open(f)) for f in glob.glob(d + '/*.json')]
m = [r['opp_bank'] - r['bank'] for r in R]; w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
print('== %s: %d 局 %d/%d/%d 得分 %.1f%% | 钱差均 %+.0f' % (lab, len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), st.mean(m) if m else 0))
PYEOF
done
$PY intent/pair_live.py $A/h49_song0928 $A/h50_song0928 2>&1 | head -1 | sed "s/^/   /" >> $LOG
echo "[$(date +%H:%M:%S)] song 重跑完成" >> $LOG
