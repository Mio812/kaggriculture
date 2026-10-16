#!/bin/bash
# 0927 h42 = h35 设计(判断层 + 原生对手模型, 无平局锁 / 影子)+ Step1009 底盘(md5 0573d4f2), 作为与 h41b 失败模式互补的第二张新底盘票。门槛同 h41b。
#   预注册(提交门槛):①对裸 Step1009 64 局 得分 ≥ 75%;②对旧 tetsutani 64 局 得分 ≥ 80%(裸 Step1009 对它 87.5%);③对 V57 64 局 得分 ≥ 85%(h26 92.2%);
#   ④precheck 4/4(单步 p99 < 200 ms, 0 异常)。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h42.log
for o in s1009:$D/ext_tetsutani_step1009_0927.py tet:$D/ext_tetsutani_dpts_0925old.py v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; do on=${o%%:*}; of=${o#*:}
  OPP=$of OUT=$A/h42_${on}_g924 NAME=h42_${on}_g924 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7h42_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  $PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
R = [json.load(open(f)) for f in glob.glob('$A/h42_${on}_g924/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
acts = collections.Counter(' / '.join('%s:%s' % (e.get('step'), e.get('act')) for e in (r.get('our_mlock') or [])) for r in R)
print('== h42 vs ${on}: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 锁动作 %s' % (len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), acts.most_common(2)))
PYEOF
done
echo "[$(date +%H:%M:%S)] h42 对局完成" >> $LOG
cp $V/sub_vT7h42_tet.py $D/sub_vT7h42_tet.py && $PY tools/precheck.py sub_vT7h42_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h42 完成" >> $LOG
