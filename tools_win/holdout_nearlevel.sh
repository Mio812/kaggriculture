#!/bin/bash
# 留出块·近水平对手类: 12 个天梯真实对手录带, 各用其自身 seed 当城; 部署形态; 我方席 0(原型语义); 4 路并行。
# 用法: bash holdout_nearlevel.sh [并行数=4]
P=${1:-4}
cd /mnt/d/kaggle/kaggriculture/tools_win
ls /mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json | xargs -P "$P" -I{} bash -c '
  f="{}"; s=$(/home/mio/lz/bin/python -c "import json; print(json.load(open(\"$f\"))[\"seed\"])")
  TAPE_FILE="$f" /home/mio/lz/bin/python planner_proto2.py --towns 1 --seeds "$s" --K 17 --procs 1 --cands W1 --opp online --obj pwin --stage2 4 --scen 3 --horizon 168 --tv 1 --opp-agent tape_agent.py 2>&1 | grep -v Warning | tail -2 | sed "s|^|[$(basename $f .json)] |"
'
echo "--- 汇总 ---"
/home/mio/lz/bin/python holdout_summary.py /mnt/d/kaggle/data/search/planner_proto_v2_W1_online_e24_h168_pwin_s4_tape_agent_t0_K17_sc3_tv1_s*.json
