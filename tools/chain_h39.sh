#!/bin/bash
# 0926: 等 h37 闸门结束 → h39(= h35 + h36 + 平局锁, 影子关即解锁)否决项:对打 h26 前 64 局 + 真实局回归 + 两个录带池 → h38 闸门 → h35c 伤害检查
cd /mnt/d/kaggle/kaggriculture; PY=/home/mio/lz/bin/python; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_veto_h2h.log
until grep -q "h37 完成" $A/_gate_h37.log 2>/dev/null; do sleep 30; done
bash tools/veto_h2h.sh h39
$PY intent/pair_live.py $A/h2h26_g924_h28 $A/h2h26_g924_h39 2>&1 | head -2 >> $LOG
for pool in ladder_opp_tapes_elite0924:elite0924:2 ladder_opp_tapes_mine:mine:1; do pd=${pool%%:*}; rest=${pool#*:}; pn=${rest%%:*}; kk=${rest#*:}
  FIX_SHOPS=1 K=$kk NPROC=8 POOL_DIRS=$pd OUT_DIR=$A/gate_${pn}_h39 $PY intent/agent_vs_pool.py "$V/sub_vT7h39_tet.py" 2>&1 | grep "池胜率" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/gate_${pn}_h26 $A/gate_${pn}_h39 2>&1 | head -2 >> $LOG
done
echo "[$(date +%H:%M:%S)] pools h39 完成" >> $LOG
bash tools/gate_h38.sh
bash tools/gate_h35c.sh
