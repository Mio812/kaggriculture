#!/bin/bash
# 0927 新底座 tetsutani Step1009(09-27 02:50 UTC 公开;裸对旧 tetsutani 56/0/8):在役 h35 / h39 对裸 Step1009 各 64 局(得分口径)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_s1009.log
S=$D/ext_tetsutani_step1009_0927.py
for v in h39 h35; do
  OPP=$S OUT=$A/s1009_g924_$v NAME=s1009_g924_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7${v}_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
for v in ('h39', 'h35'):
    R = [json.load(open(f)) for f in glob.glob('$A/s1009_g924_%s/*.json' % v)]; m = [r['opp_bank'] - r['bank'] for r in R]
    acts = collections.Counter(' / '.join('%s:%s' % (e.get('step'), e.get('act')) for e in (r.get('our_mlock') or [])) for r in R)
    leads = sorted(e.get('lead') for r in R for e in (r.get('our_mlock') or []) if e.get('step') == 144)
    print('== Step1009 vs %s: %d 局 胜/平/负 %d/%d/%d | 144 步钱差 中位 %s | 锁动作 %s' % (v, len(m), sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m), leads[len(leads) // 2] if leads else '-', acts.most_common(3)))
PYEOF
echo "[$(date +%H:%M:%S)] s1009 完成" >> $LOG
