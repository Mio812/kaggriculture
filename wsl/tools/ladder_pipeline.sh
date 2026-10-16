#!/usr/bin/env bash
# 天梯对局分析流水线(0903): bash ladder_pipeline.sh SUB [MAXDL]
#   1 采集   ladder_readout.py SUB MAXDL      (ListEpisodes 1 次; 回放 ≤MAXDL, 已有不重下)   → ladder_SUB/rows.json + 回放 json + reports/ladder_SUB_MMDD.md
#   2 重放   replay_exact.py 每局 --json       (逐位重放 + 四把尺子)                          → analysis/SUB/<ep>.json (+ 屏幕摘要)
#   3 逐日   ladder_autopsy.py 每局            (逐日双席表)                                   → analysis/SUB/<ep>_daily.txt
#   4 磁带   ladder_to_tapes.py SUB            (输局 / 对手 ≥1000 分 → dev/oppLAD_*.py, pool_ladder.json)
#   5 汇总   ladder_aggregate.py SUB           (覆盖率 X/Y, 对−我 按品类/日段/动作, Top 8 重复差距 + 出处) → analysis/SUB/aggregate_YYYYMMDD.md
#   6 登记   verify_hypothesis.py --list       (打印假设登记簿; 新差距由人写成假设 --add, 再 verify 在固定店尺子上复现金额)
# ⛔本脚本不提交、不改 prior; 任何步骤失败原样打印并继续下一步
set -u
SUB=${1:?sub id}; MAXDL=${2:-15}
PY=/home/mio/lz/bin/python; T=/home/mio/kaggriculture/tools
LAD=/mnt/d/kaggle/data/ladder_$SUB; ANA=/mnt/d/kaggle/data/analysis/$SUB
mkdir -p "$ANA"
echo "=== 1 采集 sub $SUB (≤$MAXDL 回放) ==="
$PY $T/ladder_readout.py $SUB $MAXDL 2>&1 | grep -v -i warning | tail -8 || echo "采集失败"
echo "=== 2/3 逐位重放 + 逐日表 ==="
n=0; ok=0
for f in "$LAD"/*.json; do
  ep=$(basename "$f" .json); case "$ep" in *[!0-9]*) continue;; esac
  n=$((n+1))
  if [ ! -s "$ANA/$ep.json" ]; then
    $PY $T/replay_exact.py "$f" --json "$ANA" 2>&1 | grep -v -i warning | head -1 | cut -c1-200
  fi
  [ -s "$ANA/$ep.json" ] && ok=$((ok+1))
  [ -s "$ANA/${ep}_daily.txt" ] || $PY $T/ladder_autopsy.py "$f" > "$ANA/${ep}_daily.txt" 2>/dev/null || echo "autopsy 失败 $ep"
done
echo "重放覆盖 $ok/$n"
echo "=== 4 对手磁带 ==="
$PY $T/ladder_to_tapes.py $SUB 2>&1 | grep -v -i warning | tail -5
echo "=== 5 汇总 ==="
$PY $T/ladder_aggregate.py $SUB 2>&1 | grep -v -i warning
echo "=== 6 假设登记簿 ==="
$PY $T/verify_hypothesis.py --list 2>&1 | grep -v -i warning
