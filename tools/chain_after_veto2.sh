#!/bin/bash
# 0926: 等 h35 对打否决项结束 → h26/h28 真实局回归(同 20 局, 作 h35 回归的基线)→ h35 两个录带池(与 h26 配对)→ h36 闸门
cd /mnt/d/kaggle/kaggriculture; PY=/home/mio/lz/bin/python; V=/mnt/d/kaggle/kaggriculture/dev_variants; A=/mnt/d/kaggle/data/analysis; LOG=$A/_veto_h2h.log
until grep -q "veto h35 完成" $LOG 2>/dev/null; do sleep 30; done
echo "== 回归基线 h26 / h28(同 20 局)==" >> $LOG
PKGS=$V/sub_vT7h26_tet.py,$V/sub_vT7h28_tet.py SUBS=56554227 NPROC=8 $PY intent/loss_regression.py 2>&1 | tail -8 >> $LOG
for pool in ladder_opp_tapes_elite0924:elite0924:2 ladder_opp_tapes_mine:mine:1; do pd=${pool%%:*}; rest=${pool#*:}; pn=${rest%%:*}; kk=${rest#*:}
  FIX_SHOPS=1 K=$kk NPROC=8 POOL_DIRS=$pd OUT_DIR=$A/gate_${pn}_h35 $PY intent/agent_vs_pool.py "$V/sub_vT7h35_tet.py" 2>&1 | grep "池胜率" | cut -c1-120 >> $LOG
  $PY intent/pair_live.py $A/gate_${pn}_h26 $A/gate_${pn}_h35 2>&1 | head -2 >> $LOG
done
echo "[$(date +%H:%M:%S)] pools h35 完成" >> $LOG
bash tools/gate_h36.sh
