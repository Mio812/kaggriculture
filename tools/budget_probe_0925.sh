#!/bin/bash
# 0925 再选预算探针(USER「继续进行实验」):
#   事实: 第 144 步再选在本机与 Kaggle 都被 J1C_BUDGET=8 s 截断(本机评估 ~213/401, 金牌区池 ~225/1334;天梯日志 3/3 局 step144 = 8.03-8.04 s)。
#   问题: 评估的候选数是否改变胜负?(Kaggle 更慢 ⇒ 线上评估更少 ⇒ 本地闸门可能高估判断层)
#   预注册: ① B24 vs B8(h20)四池合并 McNemar 双侧 p<0.05 且候选领先、无一池 z<-1.96 ⇒ 做线上动态预算版(按 remainingOverageTime 封顶)
#           ② B3 vs B8 合并 z<-1.96 ⇒ 线上 h20 被慢机器削弱(线上 ≈ 本地 B(8/r)), 动态预算版的线上收益按 B8 − B3 估
#   顺序: 等 knife 跑完 → 单进程逐步耗时 → 裸底盘同网格配对(V57/v13)→ B3 闸门 → B24 闸门
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; LOG=$A/_budget_probe_0925.log
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
echo "[$(date +%H:%M:%S)] 等 knife_anatomy 结束" >> $LOG
until ! pgrep -f "[k]nife_anatomy.py" >/dev/null; do sleep 20; done
echo "[$(date +%H:%M:%S)] 单进程逐步耗时(空载)" >> $LOG
OPP=$V57 $PY intent/step_timing.py $D/sub_vT7h20_tet.py 0 >> $LOG 2>&1
OPP=$V57 $PY intent/step_timing.py $D/ext_tetsutani_demand_preserving_turn_sale_timing.py 0 >> $LOG 2>&1
echo "[$(date +%H:%M:%S)] 裸底盘同网格(V57/v13)" >> $LOG
for opp in v57:$V57 v13:$V13; do on=${opp%%:*}; of=${opp#*:}
  OPP=$of OUT=$A/knife_${on}_bare GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 $PY intent/knife_anatomy.py $D/ext_tetsutani_demand_preserving_turn_sale_timing.py >> $LOG 2>&1
done
for b in 3 24; do
  echo "[$(date +%H:%M:%S)] 闸门 B$b" >> $LOG
  CAND=../../../../mnt/d/kaggle/kaggriculture/dev_variants/sub_vT7h20b${b}_tet.py TAG=h20b$b bash tools/gate_vs_h20.sh >> $LOG 2>&1
  tail -20 $A/_gate_h20b${b}_vs_h20.log >> $LOG
done
echo "[$(date +%H:%M:%S)] 预算探针完成" >> $LOG
