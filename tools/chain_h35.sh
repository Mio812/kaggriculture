#!/bin/bash
# 0926: 等 h34b 闸门结束 → h35 冒烟(2 局, 核对对手意图模型生效)→ h35 闸门
cd /mnt/d/kaggle/kaggriculture; A=/mnt/d/kaggle/data/analysis
until grep -q "h34b 完成" $A/_gate_h34.log 2>/dev/null; do sleep 30; done
OPP=/home/mio/kaggriculture/dev/ext_tetsutani_demand_preserving_turn_sale_timing.py GRID_SEED=924 SEED0=4000001 LIMIT=2 NPROC=2 OUT_JSON=$A/_smoke_h35.json \
  /home/mio/lz/bin/python intent/endgame_route_check.py dev_variants/sub_vT7h35_tet.py > $A/_smoke_h35.txt 2>&1
bash tools/gate_h35.sh
