#!/bin/bash
# 0927 2400+ 主力对手族(四回合预测:arsgorynich herd-safe-v3 / guru v4)vs h41c 与裸 Step1009, 各 64 局(得分口径)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h41c_fc.log
for who in h41c:$V/sub_vT7h41c_tet.py s1009:$D/ext_tetsutani_step1009_0927.py; do wn=${who%%:*}; wf=${who#*:}
  for o in ars:$D/ext_arsgorynich_herdsafe_v3_0925.py g4:$D/ext_guru_v4_0926.py; do on=${o%%:*}; of=${o#*:}
    OPP=$of OUT=$A/fc_${wn}_${on} NAME=fc_${wn}_${on} GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $wf 2>&1 | grep "对手胜" | cut -c1-100 >> $LOG
    $PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
R = [json.load(open(f)) for f in glob.glob('$A/fc_${wn}_${on}/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
acts = collections.Counter(' / '.join('%s:%s' % (e.get('step'), e.get('act')) for e in (r.get('our_mlock') or [])) for r in R)
leads = sorted(e.get('lead') for r in R for e in (r.get('our_mlock') or []) if e.get('step') == 144)
print('== ${wn} vs ${on}: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 144 钱差中位 %s | 锁 %s' % (len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), leads[len(leads) // 2] if leads else '-', acts.most_common(2)))
PYEOF
  done
done
echo "[$(date +%H:%M:%S)] fc 完成" >> $LOG
