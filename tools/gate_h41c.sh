#!/bin/bash
# 0927 h41c = h41b 但 d6 逐格镜像即锁(MLOCK_LEAD −1e9, 不论钱差;完全平局照旧叠影子);h41b 对旧 tetsutani 只 67.2%(d6 我方落后 $90 不锁 → 换带),
#   而裸 Step1009 对旧 tetsutani 87.5%。门槛同 h41b(预注册):对 Step1009 ≥ 75%(与 h41b 平局局构造相同, 抽 16 局核对)· 对旧 tetsutani ≥ 80% · 对 V57 ≥ 85% · precheck 4/4。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h41c.log
for o in tet:$D/ext_tetsutani_dpts_0925old.py:64 v57:$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py:64 s1009:$D/ext_tetsutani_step1009_0927.py:16; do
  on=$(echo $o | cut -d: -f1); of=$(echo $o | cut -d: -f2); lim=$(echo $o | cut -d: -f3)
  OPP=$of OUT=$A/h41c_${on}_g924 NAME=h41c_${on}_g924 GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=$lim $PY intent/record_live_pool.py $V/sub_vT7h41c_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  $PY - >> $LOG 2>&1 <<PYEOF
import json, glob, collections
R = [json.load(open(f)) for f in glob.glob('$A/h41c_${on}_g924/*.json')]; m = [r['opp_bank'] - r['bank'] for r in R]
w, t, l = sum(x > 0.5 for x in m), sum(abs(x) <= 0.5 for x in m), sum(x < -0.5 for x in m)
acts = collections.Counter(' / '.join('%s:%s' % (e.get('step'), e.get('act')) for e in (r.get('our_mlock') or [])) for r in R)
print('== h41c vs ${on}: %d 局 胜/平/负 %d/%d/%d 得分 %.1f%% | 锁动作 %s' % (len(m), w, t, l, 100 * (w + 0.5 * t) / max(1, len(m)), acts.most_common(2)))
PYEOF
done
$PY intent/pair_live.py $A/h41b_s1009_g924 $A/h41c_s1009_g924 2>&1 | head -2 >> $LOG
cp $V/sub_vT7h41c_tet.py $D/sub_vT7h41c_tet.py && $PY tools/precheck.py sub_vT7h41c_tet.py 2>&1 | grep -v "quoridor\|HP_TELEMETRY" | tail -6 >> $LOG
echo "[$(date +%H:%M:%S)] h41c 完成" >> $LOG
