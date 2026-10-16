#!/bin/bash
# 0926 新公开版 guru master-engine-v4(09-25 15:03 UTC 公开;我方底盘 = guru v3;v4 新增对手预测 _v92_predict / 按对手选路线 _V93_ROUTE_BY_RIVAL)。
#   在役 h39 / h35 与候选 h40 各打网格 924 前 64 局(得分口径);记 d6 镜像 / 锁动作分布。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_guru4.log
G4=$D/ext_guru_v4_0926.py
for v in h39 h35 h40; do
  OPP=$G4 OUT=$A/g4_g924_$v NAME=g4_g924_$v GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7${v}_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
done
$PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
for v in ('h39', 'h35', 'h40'):
    R = [json.load(open(f)) for f in glob.glob('$A/g4_g924_%s/*.json' % v)]
    m = [r['opp_bank'] - r['bank'] for r in R]
    acts = collections.Counter(' / '.join('%s:%s' % (e.get('step'), e.get('act')) for e in (r.get('our_mlock') or [])) for r in R)
    leads = sorted(e.get('lead') for r in R for e in (r.get('our_mlock') or []) if e.get('step') == 144)
    print('== guru v4 vs %s: %d 局 胜/平/负 %d/%d/%d | 144 步钱差 中位 %s | 锁动作 %s' % (v, len(m), sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m), leads[len(leads) // 2] if leads else '-', acts.most_common(3)))
PYEOF
$PY intent/pair_live.py $A/g4_g924_h39 $A/g4_g924_h40 2>&1 | head -2 >> $LOG
echo "[$(date +%H:%M:%S)] guru4 完成" >> $LOG
