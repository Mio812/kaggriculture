#!/bin/bash
# 0928 番茄块触发面定向测:只取前 7 家店 披萨 + 农贸 ≥ 3 的店序(网格 925, K=16 生成候选), h50 / h51t3 各 32 局 × 5 个镜像对手;排在 gate_h51t3 之后。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_tomato_target.log
sleep 20; while pgrep -f "tools/gate_h51t3\.sh" > /dev/null; do sleep 20; done
echo "[$(date +%H:%M:%S)] 开始" >> $LOG
for o in tet:ext_tetsutani_dpts_0925old.py v57:ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py g4:ext_guru_v4_0926.py flex:ext_flexonafft_kaggriculture_multi_route_farming_agent.py song:ext_song_0928.py; do
  on=${o%%:*}; of=$D/${o#*:}
  for t in h50 h51t3; do OPP=$of OUT=$A/tomT_${t}_$on NAME=tomT_${t}_$on GRID_SEED=925 SEED0=5000001 K=16 FILTER_PF=3 NPROC=8 RESUME=1 LIMIT=32 $PY intent/record_live_pool.py $V/sub_vT7${t}_tet.py > /dev/null 2>&1; done
  $PY intent/pair_live.py $A/tomT_h50_$on $A/tomT_h51t3_$on 2>&1 | head -1 | sed "s/^/[$on] /" >> $LOG
done
echo "[$(date +%H:%M:%S)] tomato_target 完成" >> $LOG
