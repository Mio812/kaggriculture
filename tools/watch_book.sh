#!/bin/bash
# 0924 book 建表看护(审计:book 建表 5 次静默死亡, 0 次告警)。
#   按顺序跑多个阶段;每阶段 book_build 退出码 0(期望-n 全齐)才进下一阶段,非 0 则 60 s 后续跑(缓存可续), 每阶段最多 MAX_TRY 次。
#   另起心跳:每 10 分钟写一行 时间 / trace 数 / futures 数 / 进程数 到日志。全部落 /mnt/d, 不写 /tmp。
#   ⚠️ 本脚本仍是会话子进程:会话结束它也会死 —— 这是 5 次死亡的根因;要跨会话存活须由 Windows 任务计划拉起(见 RUNS 0924)。
#   用法: TAG=ahmed56 PKG=... OPP=... ENTRIES=pool:... STAGES="2:4 2:8 6:8" bash tools/watch_book.sh
set -u
cd /mnt/d/kaggle/kaggriculture
PY=/home/mio/lz/bin/python; A=/mnt/d/kaggle/data/analysis; IDX=/mnt/d/kaggle/data/index
TAG=${TAG:?}; STEP=${STEP:-216}; MAX_TRY=${MAX_TRY:-6}; STAGES=${STAGES:-"2:4 2:8 6:8"}
WD=$A/book_$TAG; LOG=$A/_watch_book_${TAG}.log
say(){ echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }
beat(){ while true; do
  tr=$(ls "$WD" 2>/dev/null | grep -c '_trace.json$'); fu=$(ls "$WD" 2>/dev/null | grep -c '_f[0-9]*_[0-9]*\.json$')
  say "心跳 trace=$tr futures=$fu 进程=$(pgrep -fc "[p]ython intent/book_build")"; sleep 600; done; }
beat & BEAT=$!; trap 'kill $BEAT 2>/dev/null' EXIT
say "开始 TAG=$TAG STEP=$STEP 阶段=[$STAGES] PKG=$(basename "$PKG") OPP=$(basename "$OPP")"
for st in $STAGES; do
  F=${st%%:*}; TOPN=${st##*:}; OUT=$IDX/book_${TAG}_f${F}t${TOPN}.json; ok=0
  for try in $(seq 1 "$MAX_TRY"); do
    say "阶段 F=$F TOPN=$TOPN 第 $try 次 → $(basename "$OUT")"
    PKG=$PKG OPP=$OPP ENTRIES=$ENTRIES F=$F TOPN=$TOPN STEP=$STEP NPROC=${NPROC:-8} LIMIT=${LIMIT:-400} OUT=$OUT \
      $PY intent/book_build.py >> "$LOG" 2>&1; rc=$?
    if [ $rc -eq 0 ]; then say "✅ 阶段 F=$F TOPN=$TOPN 完成(期望-n 全齐)"; ok=1; break; fi
    say "⚠️ 退出码 $rc(3 = 期望-n 不齐),60 s 后续跑"; sleep 60
  done
  if [ $ok -ne 1 ]; then say "⛔ 阶段 F=$F TOPN=$TOPN 重试 $MAX_TRY 次仍未完成 —— 停止, 不进下一阶段"; exit 1; fi
done
say "全部阶段完成"
