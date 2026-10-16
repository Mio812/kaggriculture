#!/bin/bash
# 0925 夜 镜像锁人群面板(活打, 网格 924, K=2):h23c 过四池(z +6.28)但对打 h17 否决(52.3% vs 80.5%)⇒ 锁是对人群的押注;
#   录带池不会对我方的锁做反应 ⇒ 用天梯上常见的活公开 agent 量 h20 vs h23c(同局配对)。结果只作人群押注的证据, 不改预注册判决。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; LOG=$A/_panel_lock_0925.log
until ! pgrep -f "[g]ate_h25.sh" >/dev/null; do sleep 20; done
for opp in hyb2965:ext_haideptry_the_2965_master_hybrid_engine.py th2945:ext_thomas2945.py leo:ext_leoprovorov_a_song_of_ice_and_fire_fixed_flexible.py nihpop:ext_nihilisticneuralnet_kaggriculture_population_robust_economy.py; do
  on=${opp%%:*}; of=$D/${opp#*:}
  for arm in h20:$D/sub_vT7h20_tet.py h23c:/mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h23c_tet.py; do nm=${arm%%:*}; pk=${arm#*:}
    OPP=$of OUT=$A/panel_${on}_${nm} NAME=panel_${on}_${nm} GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $pk 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
  done
  $PY intent/pair_live.py $A/panel_${on}_h20 $A/panel_${on}_h23c >> $LOG 2>&1
done
echo "[$(date +%H:%M:%S)] 面板完成" >> $LOG
