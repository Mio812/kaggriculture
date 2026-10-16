#!/bin/bash
# 0926 h39c = h39 但:d6 逐格相同即用原生对手模型(不论钱差, 无影子保护);只锁完全平局(影子);领先的镜像局(同计划领先组)交给判断层。
#   依据:h35c 真实局回归 负翻胜 6/15(多翻 otouhu / Munal = 领先组)· 胜翻负 0/5。
#   预注册(相对 h39 的替换判据):①真实局回归(负翻胜 − 胜翻负)≥ h39 的 +4;②V57 / v13 活打与 h26 配对各 z > −1.96(领先组本地代表, 锁在此 92.2 / 97.7%);
#   ③对打 h26 前 64 局得分与 h39 配对 z > −1.96;④两个录带池与 h26 配对各 z > −1.96。自镜像(平局组)与 h39 构造上相同, 不重跑。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_gate_h39c.log
PKGS=$V/sub_vT7h39c_tet.py SUBS=56554227 NPROC=8 $PY intent/loss_regression.py 2>&1 | grep -v quoridor | tail -2 >> $LOG
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py
for opp in v57:$V57 v13:$V13; do on=${opp%%:*}; of=${opp#*:}
  GRID_SEED=924 SEED0=4000001 OPP=$of OUT=$A/gate_${on}_g924_h39c NAME=gate_${on}_g924_h39c K=2 NPROC=8 RESUME=1 $PY intent/record_live_pool.py $V/sub_vT7h39c_tet.py 2>&1 | grep "对手胜" | cut -c1-110 >> $LOG
  $PY intent/pair_live.py $A/gate_${on}_g924_h26 $A/gate_${on}_g924_h39c 2>&1 | head -2 >> $LOG
done
OPP=$V/sub_vT7h26_tet.py OUT=$A/h2h26_g924_h39c NAME=h2h26_g924_h39c GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 RESUME=1 LIMIT=64 $PY intent/record_live_pool.py $V/sub_vT7h39c_tet.py 2>&1 | grep "对手胜" | cut -c1-120 >> $LOG
$PY intent/pair_live.py $A/h2h26_g924_h39 $A/h2h26_g924_h39c 2>&1 | head -2 >> $LOG
for pool in ladder_opp_tapes_elite0924:elite0924:2 ladder_opp_tapes_mine:mine:1; do pd=${pool%%:*}; rest=${pool#*:}; pn=${rest%%:*}; kk=${rest#*:}
  FIX_SHOPS=1 K=$kk NPROC=8 POOL_DIRS=$pd OUT_DIR=$A/gate_${pn}_h39c $PY intent/agent_vs_pool.py "$V/sub_vT7h39c_tet.py" 2>&1 | grep "池胜率" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/gate_${pn}_h26 $A/gate_${pn}_h39c 2>&1 | head -2 >> $LOG
done
echo "[$(date +%H:%M:%S)] h39c 完成" >> $LOG
