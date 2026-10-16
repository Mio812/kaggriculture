#!/bin/bash
# 天梯合法形态规划器(L2/live, 诚实种子, ROLL_PER_STEP=4 确定性尺) vs 12 真实录带(各自城, 真店, 席 0), 基座 vN22a; 4 路并行。
P=${1:-4}
cd /mnt/d/kaggle/kaggriculture/ladder_planner
ls /mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json | xargs -P "$P" -I{} bash -c '
  f="{}"; s=$(/home/mio/lz/bin/python -c "import json; print(json.load(open(\"$f\"))[\"seed\"])")
  TAPE_FILE="$f" /home/mio/lz/bin/python offline_harness.py --seeds "$s" --me /home/mio/kaggriculture/dev/vN22a.py --opp /home/mio/kaggriculture/dev/tape_agent.py --mode L --apply live --l-prefix inforce --shops real --seed-mode honest --roll-per-step 4 --procs 1 --seat 0 2>&1 | grep -v Warning | grep -E "^ +[0-9]{6,}" | sed "s|^|[$(basename $f .json)] |"
'
