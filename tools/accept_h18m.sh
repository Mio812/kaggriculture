#!/bin/bash
# 0924 夜:对手混合 book(h18m)验收 —— 全部在 book 覆盖的 233 个前缀上, 种子 5000001+ / 4-8 号店 GRID_SEED 925(与建表未来不相交), K=1。
#   臂:h17(基线)· h18c(只对 V56 建的 book, 对照:跨血统衰减)· h18m(对手混合 book)
#   池:V57、thomas v13(混合内)· k0006(留出公开件)· 金牌区 elite0922(留出私有族录带, 全池, 不能按前缀限定)
#   预注册:混合内两池 h18m>h17 合并 McNemar p<0.05;留出各池 z>−1.96(底线), 留出合并 p<0.05 且为正 ⇒ 泛化成立;报命中率与三层归因。
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; D=/home/mio/kaggriculture/dev; A=/mnt/d/kaggle/data/analysis; I=/mnt/d/kaggle/data/index; LOG=$A/_accept_h18m.log
say(){ echo "[$(date '+%m-%d %H:%M')] $*" | tee -a $LOG; }
i=0; until grep -q "阶段 F=4 TOPN=4 完成" $A/_watch_book_mix4.log 2>/dev/null || [ $i -ge 400 ]; do sleep 60; i=$((i+1)); done
grep -q "阶段 F=4 TOPN=4 完成" $A/_watch_book_mix4.log || { say "⛔ 混合建表未完成(期望-n 不齐或被杀), 不验收"; exit 1; }
say "混合建表完成:"; grep -E "期望-n|表 /" $A/_watch_book_mix4.log | tail -2 | tee -a $LOG
$PY tools/pack_vt7.py $I/routes_tetsutani_v7.json $D/sub_vT7h18m_tet.py HYBRID=1 HYBRID_SRC=$D/ext_ahmed56.py ENGINE=1 J1=0 J1C=1 OBJ=win J1C_S=16 J1C_BUDGET=8 HY_FRONTRUN=1 J1C_COWCAP=12 J1C_STEPS=144,216,288,360 CORPUS_LIB=$I/corpus_lib_0920_d6m.json BOOK=$I/book_mix4_f4t4.json J1C_BOOK=1 J1C_BOOK_MIN=500 2>&1 | tail -1 | tee -a $LOG
$PY tools/precheck.py $D/sub_vT7h18m_tet.py 2>&1 | tail -4 | tee -a $LOG
V57=$D/ext_ahmedberatozer_kaggriculture_v57_funding_order_invariant.py; V13=$D/ext_thomas_v13.py; K6=$D/ext_k0006_unin.py
for opp in v57:$V57 v13:$V13 k0006:$K6; do on=${opp%%:*}; of=${opp#*:}
  for arm in h17:sub_vT7h17_tet.py h18c:sub_vT7h18c_tet.py h18m:sub_vT7h18m_tet.py; do nm=${arm%%:*}; pk=${arm#*:}
    PREFIX_BOOK=$I/book_ahmed56_f2t4.json GRID_SEED=925 SEED0=5000001 OPP=$of OUT=$A/diagbook_${on}_$nm NAME=diagbook_${on}_$nm K=1 NPROC=8 RESUME=1 \
      $PY intent/record_live_pool.py $D/$pk 2>&1 | grep "对手胜" | cut -c1-100 | tee -a $LOG
  done
done
FIX_SHOPS=1 K=2 NPROC=8 POOL_DIRS=ladder_opp_tapes_elite0922 OUT_DIR=$A/gate_elite0922_h18m $PY intent/agent_vs_pool.py "$D/sub_vT7h18m_tet.py" 2>&1 | grep "池胜率" | cut -c1-120 | tee -a $LOG
say "================ 混合内(V57, v13):h17 vs h18m ================"
$PY intent/gate_report.py $A/diagbook_v57_h17:$A/diagbook_v57_h18m $A/diagbook_v13_h17:$A/diagbook_v13_h18m 2>&1 | tee -a $LOG
say "================ 留出(k0006 前缀 + 金牌区全池):h17 vs h18m ================"
TEAMS=1 $PY intent/gate_report.py $A/diagbook_k0006_h17:$A/diagbook_k0006_h18m $A/gate_elite0922_h17:$A/gate_elite0922_h18m 2>&1 | tee -a $LOG
say "================ 对照:只对 V56 建的 book(h18c)跨血统 ================"
$PY intent/gate_report.py $A/diagbook_v13_h17:$A/diagbook_v13_h18c $A/diagbook_k0006_h17:$A/diagbook_k0006_h18c 2>&1 | tee -a $LOG
say "验收完成"
